from pathlib import Path
import polars as pl
import pytest

import select_tracks


@pytest.fixture
def embeat(tmp_path):
    """A small Embeat-like table: years 1995-2025, some duplicate ISRCs and reissues."""
    n = 3000
    rows = {
        "track_id": [f"sp{i:05d}" for i in range(n)],
        "isrc": [f"US{(i % 2600):010d}" for i in range(n)],            # ~400 duplicate recordings
        "track_name": [("Song (Remastered 2015)" if i % 97 == 0 else f"Song {i}") for i in range(n)],
        "album_name": ["Album"] * n,
        "release_year": [1995 + (i % 31) for i in range(n)],
        "popularity": [1 - i / n for i in range(n)],
        "tempo": [120.0] * n,
    }
    d = tmp_path / "embeat"; d.mkdir()
    pl.DataFrame(rows).write_parquet(d / "part-0.parquet")
    return d


def test_batches_never_overlap(embeat, tmp_path):
    out = tmp_path / "tracks.parquet"
    select_tracks.select(str(embeat), str(out), n=300, min_year=2021)
    b1 = pl.read_parquet(out)
    assert b1["release_year"].min() >= 2021 and (b1["batch"] == 1).all()

    select_tracks.select(str(embeat), str(out), n=500, min_year=2000, max_year=2020,
                         append=str(out), batch=2)
    both = pl.read_parquet(out)
    b2 = both.filter(pl.col("batch") == 2)
    assert both.filter(pl.col("batch") == 1).height == b1.height          # batch 1 untouched
    assert b2.height == 500 and b2["release_year"].is_between(2000, 2020).all()
    assert both["isrc"].n_unique() == both.height                         # no recording twice
    assert both["track_id"].n_unique() == both.height
    assert not b2["track_name"].str.contains("Remastered").any()


def test_old_selection_without_batch_column(embeat, tmp_path):
    out = tmp_path / "tracks.parquet"
    select_tracks.select(str(embeat), str(out), n=200, min_year=2021)
    pl.read_parquet(out).drop("batch").write_parquet(out)                 # like the first real run
    select_tracks.select(str(embeat), str(out), n=100, min_year=2000, max_year=2020,
                         append=str(out), batch=2)
    assert sorted(pl.read_parquet(out)["batch"].unique().to_list()) == [1, 2]


def test_same_batch_number_refused(embeat, tmp_path):
    out = tmp_path / "tracks.parquet"
    select_tracks.select(str(embeat), str(out), n=100, min_year=2021)
    with pytest.raises(SystemExit):
        select_tracks.select(str(embeat), str(out), n=100, min_year=2000, append=str(out), batch=1)


@pytest.fixture
def skewed(tmp_path):
    """Spotify-like popularity: most songs near zero, few hits. 2015-2024, 200k rows."""
    import numpy as np
    rng = np.random.default_rng(0)
    n = 200_000
    pop = np.clip(rng.exponential(0.06, n), 0, 1)
    pop[rng.random(n) < 0.35] = 0.0                                  # many songs with no plays
    d = tmp_path / "skewed"; d.mkdir()
    pl.DataFrame({
        "track_id": [f"t{i:07d}" for i in range(n)],
        "isrc": [f"QZ{i:010d}" for i in range(n)],
        "track_name": [f"Song {i}" for i in range(n)],
        "album_name": ["Album"] * n,
        "release_year": rng.integers(2015, 2025, n),
        "popularity": pop,
        "tempo": [120.0] * n,
    }).write_parquet(d / "part-0.parquet")
    return d


def test_balanced_sample_covers_all_popularity_levels(skewed, tmp_path):
    out = tmp_path / "tracks.parquet"
    select_tracks.select(str(skewed), str(out), n=500, min_year=2015)          # batch 1: top songs
    select_tracks.select(str(skewed), str(out), n=2000, min_year=2015, max_year=2024,
                         append=str(out), batch=2, sample="balanced")
    df = pl.read_parquet(out)
    top, bal = df.filter(pl.col("batch") == 1), df.filter(pl.col("batch") == 2)
    assert bal.height == 2000 and df["isrc"].n_unique() == df.height
    # every row gets a within-year percentile; top songs sit near 1, the balanced sample spreads out
    assert top["pop_pct_year"].min() > 0.95
    hist = (bal["pop_pct_year"] * 10).floor().clip(0, 9).value_counts()
    assert bal["pop_pct_year"].quantile(0.1) < 0.3 and bal["pop_pct_year"].quantile(0.9) > 0.7
    assert hist.height >= 6                                                     # many popularity levels present
    # every year represented roughly equally
    per_year = bal["release_year"].value_counts()["count"]
    assert per_year.min() > 0.6 * per_year.max()
    assert (tmp_path / "year_popularity_quantiles.parquet").exists()


def test_ids_file_selects_exactly_those_songs_any_year(embeat, tmp_path):
    out = tmp_path / "tracks.parquet"
    select_tracks.select(str(embeat), str(out), n=200, min_year=2021)
    first = pl.read_parquet(out)
    allrows = pl.read_parquet(list(embeat.rglob("*.parquet")))
    old = allrows.filter(pl.col("release_year") < 2010)["track_id"].head(15).to_list()
    already = first["track_id"].head(5).to_list()
    ids = tmp_path / "midi_ids.csv"
    pl.DataFrame({"track_id": old + already + ["not-a-real-id"], "match_level": "title+artist"}).write_csv(ids)
    select_tracks.select(str(embeat), str(out), min_year=2021, append=str(out), batch=4, ids=str(ids))
    df = pl.read_parquet(out)
    b4 = df.filter(pl.col("batch") == 4)
    assert set(b4["track_id"]) <= set(old)                      # only listed songs, old years allowed
    assert b4.height >= 1 and not set(b4["track_id"]) & set(already)   # nothing already crawled
    assert df["track_id"].n_unique() == df.height


def test_unpopular_sample_takes_only_low_percentile_songs(embeat, tmp_path):
    out = tmp_path / "tracks.parquet"
    select_tracks.select(str(embeat), str(out), n=200, min_year=2021)
    select_tracks.select(str(embeat), str(out), n=150, min_year=2000, max_year=2024, append=str(out),
                         batch=5, sample="unpopular", keep_per_mille=1000, max_pct=0.3)
    df = pl.read_parquet(out)
    b5 = df.filter(pl.col("batch") == 5)
    assert 100 <= b5.height <= 150
    assert b5["pop_pct_year"].drop_nulls().max() <= 0.3 + 1e-9
    assert df["track_id"].n_unique() == df.height
    assert b5.columns == df.columns                                   # full rows were fetched


def test_report_counts_low_popularity_with_audio(tmp_path, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("report", Path(__file__).resolve().parents[1] / "crawler" / "report.py")
    report = importlib.util.module_from_spec(spec); spec.loader.exec_module(report)
    m = pl.DataFrame({"track_id": [f"t{i}" for i in range(10)], "batch": [1] * 5 + [3] * 5,
                      "status": ["done", "done", "no_match", "done", "no_preview"] * 2,
                      "pop_pct_year": [0.05, 0.1, 0.2, 0.8, 0.25, 0.9, 0.15, 0.3, 0.5, 0.02]})
    m.write_parquet(tmp_path / "manifest.parquet")
    report.report(tmp_path / "manifest.parquet", 0.3)
    text = capsys.readouterr().out
    assert "7 selected, 3 with audio" in text
