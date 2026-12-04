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
