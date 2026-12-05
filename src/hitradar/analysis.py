"""Shared helpers for the analysis notebooks: cached samples and a metadata-only feature matrix.

    from hitradar.analysis import load_sample, build_features

    df = load_sample("all", n=300_000)          # random sample, cached on disk
    X, names = build_features(df, genres=True)  # standardized, ready for PCA / clustering / kNN
"""

import numpy as np
import pandas as pd
import pyarrow.compute as pc
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import StandardScaler, normalize

from hitradar.config import repo_path
from hitradar.data.load import load_embeat
from hitradar.data.subsets import load_subset

AUDIO = ["danceability", "energy", "loudness", "speechiness", "acousticness",
         "instrumentalness", "liveness", "valence", "tempo"]
META = ["popularity", "explicit", "artist_popularity", "release_year", "duration",
        "time_signature", "key", "mode"]
TEXT = ["track_id", "track_name", "artist_id", "artist_name", "artist_genres", "album_name"]
COLUMNS = TEXT + META + AUDIO
CACHE = repo_path("data/processed/analysis")


def load_sample(subset: str = "all", n: int = 300_000, seed: int = 0) -> pd.DataFrame:
    """Random sample of n rows of a subset (see hitradar.data.subsets), cached as parquet.

    The first call for a subset scans the data (about 1 to 3 minutes for "all"); later calls are instant.
    """
    path = CACHE / f"sample_{subset}_{n}_{seed}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    scanner = load_subset(subset, columns=COLUMNS) if subset != "all" else load_embeat().scanner(columns=COLUMNS)
    total = scanner.count_rows()
    keep = np.sort(np.random.default_rng(seed).choice(total, size=min(n, total), replace=False))
    parts, offset = [], 0
    for batch in scanner.to_batches():  # stream: never holds the full table
        lo, hi = np.searchsorted(keep, [offset, offset + batch.num_rows])
        if hi > lo:
            parts.append(batch.take(keep[lo:hi] - offset))
        offset += batch.num_rows
    import pyarrow as pa
    df = pa.Table.from_batches(parts).to_pandas().reset_index(drop=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows whose metadata is clearly a placeholder (tempo 0, year 0, duration < 30s, no audio features)."""
    ok = (df.tempo > 0) & (df.release_year >= 1900) & (df.duration >= 30) & df.danceability.notna()
    return df[ok].reset_index(drop=True)


def load_artist_sample(n_artists: int = 8000, min_tracks: int = 5, max_tracks: int = 300, seed: int = 0) -> pd.DataFrame:
    """All tracks of a random set of artists (cached). Dense per artist, so "same artist" can be used to judge similarity.

    Artists with fewer than min_tracks or more than max_tracks tracks are skipped (mega-catalogues are mostly non-music or re-releases).
    Duplicates of the same (title, artist) are dropped and the rows go through clean().
    """
    import pyarrow as pa
    path = CACHE / f"artists_{n_artists}_{min_tracks}_{max_tracks}_{seed}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    d = load_embeat()
    vc = pc.value_counts(d.to_table(columns=["artist_id"])["artist_id"])
    ids, cnt = vc.field("values"), vc.field("counts")
    cand = pc.filter(ids, pc.and_(pc.greater_equal(cnt, min_tracks), pc.less_equal(cnt, max_tracks)))
    chosen = cand.take(pa.array(np.random.default_rng(seed).choice(len(cand), min(n_artists, len(cand)), replace=False)))
    df = d.scanner(columns=COLUMNS, filter=pc.field("artist_id").isin(chosen)).to_table().to_pandas()
    df = df[~df.assign(t=df.track_name.str.lower()).duplicated(["t", "artist_id"])]
    df = clean(df)
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df


def load_lyrics_artists(n_artists: int = 3000, min_tracks: int = 8, max_tracks: int = 150, seed: int = 0) -> pd.DataFrame:
    """Metadata + lyrics text for all lyric-matched tracks of a random set of artists (cached).

    Dense per artist (like load_artist_sample) so that "same artist" can be used as a similarity proxy on lyrics.
    Columns: COLUMNS + genius_tag, genius_year, lyrics. Only artists with min_tracks..max_tracks lyric-matched tracks.
    """
    import pyarrow.dataset as pds
    import pyarrow.parquet as pq
    from hitradar.data.load import load_lyrics
    path = CACHE / f"lyrics_artists_{n_artists}_{min_tracks}_{max_tracks}_{seed}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    ids = load_lyrics(columns=["track_id"])["track_id"].combine_chunks()
    meta = load_embeat().scanner(columns=COLUMNS, filter=pc.field("track_id").isin(ids)).to_table().to_pandas()
    meta = meta[~meta.assign(t=meta.track_name.str.lower()).duplicated(["t", "artist_id"])]
    n = meta.groupby("artist_id").size()
    cand = n[(n >= min_tracks) & (n <= max_tracks)].index.to_numpy()
    chosen = np.random.default_rng(seed).choice(cand, min(n_artists, len(cand)), replace=False)
    meta = clean(meta[meta.artist_id.isin(chosen)])
    import pyarrow as pa
    lyr = pds.dataset(repo_path("data/processed/lyrics.parquet")).to_table(
        columns=["track_id", "genius_tag", "genius_year", "lyrics"], filter=pc.field("track_id").isin(pa.array(meta.track_id))).to_pandas()
    df = meta.merge(lyr, on="track_id").reset_index(drop=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    return df


def genre_matrix(genres: pd.Series, top: int = 300):
    """Multi-hot (sparse) matrix of the `top` most common genre tags, plus the tag names."""
    cv = CountVectorizer(tokenizer=lambda s: [g.strip() for g in s.split(",") if g.strip()],
                         lowercase=False, token_pattern=None, binary=True, max_features=top)
    G = normalize(cv.fit_transform(genres.fillna("")).astype(float))  # L2 rows: a track with 6 tags is not 6x louder
    return G, cv.get_feature_names_out()


def build_features(df: pd.DataFrame, audio=True, extra=True, genres=False, genre_dims=20, genre_weight=0.5,
                   weights: dict | None = None):
    """Standardized numeric matrix from metadata only. Returns (X, column_names).

    audio  : the 9 Spotify audio features (duration and loudness tamed, tempo kept as is).
    extra  : explicit, mode, key (sin/cos, it is circular), time signature, release year.
    genres : SVD of the multi-hot artist genres (genre_dims columns, scaled by genre_weight). Half the tracks have no genre: those get 0s.
    weights: optional {column: multiplier} applied after scaling (e.g. {"energy": 2}).
    """
    cols = {}
    if audio:
        for c in AUDIO:
            cols[c] = df[c].to_numpy(float)
        cols["log_duration"] = np.log1p(df.duration.to_numpy(float))
    if extra:
        cols["explicit"] = df.explicit.to_numpy(float)
        cols["mode"] = df["mode"].to_numpy(float)
        cols["key_sin"] = np.sin(2 * np.pi * df.key / 12)
        cols["key_cos"] = np.cos(2 * np.pi * df.key / 12)
        cols["time_sig_4"] = (df.time_signature == 4).to_numpy(float)
        cols["release_year"] = df.release_year.to_numpy(float)
    base = pd.DataFrame(cols)
    X = StandardScaler().fit_transform(base.to_numpy()) if len(base.columns) else np.empty((len(df), 0))
    names = list(base.columns)
    if weights:
        for i, c in enumerate(names):
            X[:, i] *= weights.get(c, 1.0)
    if genres:
        G, _ = genre_matrix(df.artist_genres)
        Z = TruncatedSVD(genre_dims, random_state=0).fit_transform(G)
        Z = Z / (Z.std(axis=0) + 1e-9) * genre_weight  # each genre component unit variance, then down-weighted
        X = np.hstack([X, Z])
        names += [f"genre_svd{i}" for i in range(genre_dims)]
    return X, names


# Ordered: the first family whose pattern matches any artist tag wins. Approximate on purpose (6k distinct tags).
FAMILIES = [
    ("spoken/ambient", r"hoerspiel|asmr|sleep|writing|meditation|white noise|nature sounds|audiobook|comedy|podcast|quran|"
                       r"lullaby|study|relaxation|kinder|children|storytelling|spoken"),
    ("classical", r"classical|baroque|romantic era|early music|opera|orchestra|symphon|chamber|renaissance|choral|string quartet"),
    ("metal", r"metal"),
    ("hip hop", r"hip hop|rap|trap|drill|grime"),
    ("latin", r"latin|reggaeton|norteno|mexicana|banda|corrido|cumbia|salsa|bachata|urbano|tango|sertanejo|forro|bossa|mpb"),
    ("electronic", r"house|techno|edm|electro|trance|dubstep|drum and bass|ambient|synth|downtempo|psytrance|breakbeat"),
    ("rock/indie", r"rock|punk|indie|grunge|emo|alternative|shoegaze|new wave"),
    ("country/folk", r"country|bluegrass|folk|americana|singer-songwriter"),
    ("r&b/soul", r"r&b|soul|funk|motown|disco|gospel"),
    ("jazz/blues", r"jazz|blues|swing|bebop"),
    ("world", r"reggae|dancehall|afro|arab|turkish|filmi|bollywood|carnatic|bhajan|chanson|schlager|anime|mandopop|c-pop|k-pop|j-pop"),
    ("pop", r"pop|adult standards|boy band"),
]


def genre_family(genres: pd.Series) -> pd.Series:
    """Coarse genre family per track from the artist tags (see FAMILIES). '' = no tags, 'other' = tags but no match."""
    g = genres.fillna("").str.lower()
    out = pd.Series("other", index=g.index)
    out[g == ""] = ""
    todo = g != ""
    for name, pat in FAMILIES:
        hit = todo & g.str.contains(pat, regex=True)
        out[hit] = name
        todo &= ~hit
    return out


def self_check() -> None:
    df = pd.DataFrame({c: [1.0, 2.0, 3.0, 4.0] for c in AUDIO + META})
    df["artist_genres"] = ["pop, rock", "", "pop", "jazz"]
    X, names = build_features(df, genres=True, genre_dims=2)
    assert X.shape == (4, len(names)) and np.isfinite(X).all()
    assert genre_family(df.artist_genres).tolist() == ["rock/indie", "", "pop", "jazz/blues"]


if __name__ == "__main__":
    self_check()
    print("ok")
