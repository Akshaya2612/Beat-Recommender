"""Builds notebooks/stage5_hidden_gems.ipynb (run once after editing the cells below).

    python tools/build_hidden_gems_notebook.py
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
    md("""<a href="https://colab.research.google.com/github/Akshaya2612/Beat-Recommender/blob/feature/hidden-gems/notebooks/stage5_hidden_gems.ipynb" target="_parent"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a>

# Stage 5 · Hidden gems: unpopular songs that sound like hits

**Question.** Our audio catalog (273,676 songs) is the popular end of each era. We crawled about 5,000 songs from
the **bottom** of the popularity list. Two questions for them:

1. **Hidden gems.** Which unpopular songs *sound like hits*? For each one we find its 10 closest-sounding catalog
   songs (other artists only) and count how many are hits of their decade.
2. **Can the audio tell the bottom from the top?** Can MERT audio vectors separate these unpopular songs from hits,
   and is that better than Spotify's audio features?

**No model is trained or changed.** We use the frozen MERT vectors (the "style" vectors of the demo) for both the
catalog and the new songs, so they live in the same space. Runs on CPU in a few minutes.

**Inputs**

| What | Where | Secret |
|---|---|---|
| catalog, style vectors, centering vector | Hugging Face model repo written by stage 4 | `HF_TOKEN` |
| the new batch's songs and metadata | Azure: root `manifest.parquet` once the crawl has finished, otherwise the crawler's selection `tracks.parquet` on the `work` file share | `AZURE_CONN` |
| their MERT vectors | Azure container `deezer`, `embeddings/mert/` | `AZURE_CONN` |

Embed the new previews first (`notebooks/embed_free_gpu.ipynb` on Colab, or `modal run --detach embed_modal.py`).
It works while the crawl is still running: it uses the songs whose previews are already saved and embedded."""),
    code("%pip install -q polars pyarrow huggingface_hub azure-storage-blob azure-storage-file-share scikit-learn"),
    code('''import os, re, sys, json, random
from pathlib import Path
import numpy as np, polars as pl, pandas as pd
import matplotlib.pyplot as plt

SEED = 510
random.seed(SEED); np.random.seed(SEED)
DATA = Path("data"); DATA.mkdir(exist_ok=True)
OUT = Path("out"); OUT.mkdir(exist_ok=True)
TEST_DATA = os.environ.get("NB_TEST_DATA")      # only used for offline testing

def get_secret(name):
    # Colab Secrets, Kaggle Secrets, an environment variable, or a prompt, in that order (whitespace stripped).
    value = None
    try:
        from google.colab import userdata
        value = userdata.get(name)
    except Exception:
        pass
    if not value:
        try:
            from kaggle_secrets import UserSecretsClient
            value = UserSecretsClient().get_secret(name)
        except Exception:
            pass
    if not value:
        value = os.environ.get(name)
    if not value:
        from getpass import getpass
        value = getpass(f"{name}: ")
    return value.strip()

def l2n(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-8)

def lead_artist(s):
    s = re.split(r",|&|;| feat\\.? | ft\\.? | x ", str(s or ""), maxsplit=1, flags=re.I)[0]
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()'''),
    md("## 0. Settings"),
    code('''MODEL_REPO = "akshayaGPT/beat-recommender-stage4"   # written by stage 4 (catalog.parquet, style.npy, style_center.npy)
CONTAINER = "deezer"
NEW_BATCH = None          # batch number of the unpopular crawl; None = the newest batch in the crawler's selection
K = 10                    # neighbours per song
GEM_MIN_HITS = 5          # a hidden gem: at least this many of its K nearest songs are hits
# "Functional audio" (sleep sounds, white noise...) is not music anyone would call a hidden gem: left out.
FUNCTIONAL_GENRES = r"\\b(?:sleep|white noise|brown noise|pink noise|color noise|rain|ocean|nature|lullaby|lullabies|meditation|asmr|sound effects|binaural|environmental|background music|relaxation|study beats)\\b"
FUNCTIONAL_TITLES = r"\\b(?:white noise|brown noise|pink noise|rain sounds|ocean waves|sleep|asmr|lullaby)\\b"
'''),
    md("""## 1. The catalog (from the stage 4 model repo)

`style.npy` holds one unit vector per catalog song: its MERT mean vector minus the training-set centre, normalised.
A **hit** is the top 10% of popularity within its decade, the same rule as the hit analysis and the demo badge."""),
    code('''if TEST_DATA:
    files = {f: Path(TEST_DATA) / "hf" / f for f in ["catalog.parquet", "style.npy", "style_center.npy"]}
else:
    from huggingface_hub import hf_hub_download
    token = get_secret("HF_TOKEN")
    files = {f: Path(hf_hub_download(MODEL_REPO, f, token=token)) for f in ["catalog.parquet", "style.npy", "style_center.npy"]}

cat = pl.read_parquet(files["catalog.parquet"]).to_pandas()
STYLE = np.load(files["style.npy"]).astype(np.float32)
CENTER = np.load(files["style_center.npy"]).astype(np.float32)
assert len(cat) == len(STYLE), (len(cat), STYLE.shape)

cat["decade"] = (cat["release_year"] // 10 * 10).astype("Int64")
cut = cat.groupby("decade")["popularity"].transform(lambda p: p.quantile(0.9))
cat["hit"] = cat["popularity"] >= cut
cat["artist_key"] = cat["artist"].map(lead_artist)
CAT_IDS = set(cat["track_id"])
print(f"catalog: {len(cat):,} songs | style vectors {STYLE.shape} | hits {cat.hit.mean():.1%}")'''),
    md("""## 2. The new, unpopular songs (from Azure)

The crawler writes `manifest.parquet` only when a crawl finishes, so while it is still running we read the batch's
songs from its selection file (`tracks.parquet` on the `work` file share: every selected song with its metadata and
`batch`). A song counts once its preview has been embedded: we join each one to its MERT mean vector
(`slice == -1`), downloading only the embedding parts whose `.ids` files contain these songs."""),
    code('''if TEST_DATA:
    AZ = Path(TEST_DATA) / "azure"
    man = pl.read_parquet(AZ / "manifest.parquet")
    sel = pl.read_parquet(AZ / "share" / "tracks.parquet")
    part_ids = {p.with_suffix(".parquet"): set(p.read_text().split()) for p in (AZ / "embeddings" / "mert").glob("*.ids")}
    def read_part(p): return pl.read_parquet(p)
else:
    from azure.storage.blob import ContainerClient
    from azure.storage.fileshare import ShareFileClient
    conn = get_secret("AZURE_CONN")
    cc = ContainerClient.from_connection_string(conn, CONTAINER)
    (DATA / "manifest.parquet").write_bytes(cc.download_blob("manifest.parquet").readall())
    man = pl.read_parquet(DATA / "manifest.parquet")
    share = ShareFileClient.from_connection_string(conn, share_name="work", file_path="tracks.parquet")
    (DATA / "tracks.parquet").write_bytes(share.download_file().readall())
    sel = pl.read_parquet(DATA / "tracks.parquet")
    part_ids = {}
    for b in cc.list_blobs(name_starts_with="embeddings/mert/"):
        if b.name.endswith(".ids"):
            part_ids[b.name[:-4] + ".parquet"] = set(cc.download_blob(b.name).readall().decode().split())
    def read_part(name):
        dest = DATA / name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(cc.download_blob(name).readall())
        return pl.read_parquet(dest)

# Functional audio in the catalog (white noise, sleep sounds...) can be "hits" too; flag it from the merged manifest's
# artist genres and titles so it is neither counted as a hit nor used as a neighbour.
if TEST_DATA:
    mm = pl.read_parquet(AZ / "merged" / "manifest.parquet")
else:
    (DATA / "merged_manifest.parquet").write_bytes(cc.download_blob("merged/manifest.parquet").readall())
    mm = pl.read_parquet(DATA / "merged_manifest.parquet")
mm = mm.select([c for c in ["track_id", "artist_genres"] if c in mm.columns]).to_pandas()
g = cat[["track_id", "name"]].merge(mm, on="track_id", how="left")
cat["functional"] = (g["artist_genres"].fillna("").astype(str).str.contains(FUNCTIONAL_GENRES, case=False, regex=True)
                     | g["name"].astype(str).str.contains(FUNCTIONAL_TITLES, case=False, regex=True)).to_numpy()
print(f"catalog functional audio: {cat.functional.sum():,} songs ({cat.functional.mean():.1%}), "
      f"{(cat.functional & cat.hit).sum():,} of them 'hits' (left out below)")

if "batch" not in sel.columns:
    sel = sel.with_columns(pl.lit(1).alias("batch"))
print("crawler selection:", sel.group_by("batch").len().sort("batch").rows(), "| finished crawls in the manifest:",
      sorted(set(man["batch"].to_list())) if "batch" in man.columns else "no batch column")
batch = NEW_BATCH if NEW_BATCH is not None else int(sel["batch"].max())
if "batch" in man.columns and batch in set(man["batch"].to_list()):
    src = man.filter((pl.col("batch") == batch) & (pl.col("status") == "done")); where = "manifest (crawl finished)"
else:
    src = sel.filter(pl.col("batch") == batch); where = "selection file (crawl still running or unfinished)"
new = src.to_pandas()
new = new[~new["track_id"].isin(CAT_IDS)].reset_index(drop=True)          # in case a song is also in the catalog
want = set(new["track_id"])
parts = [p for p, ids in part_ids.items() if ids & want]
emb = pl.concat([read_part(p).filter((pl.col("slice") == -1) & pl.col("track_id").is_in(list(want)))
                 .select("track_id", "vector") for p in parts]) if parts else None
assert emb is not None and emb.height, f"no MERT vectors yet for batch {batch}: embed the new previews first"
vec = dict(zip(emb["track_id"].to_list(), emb["vector"].to_numpy()))
print(f"batch {batch} from the {where}: {len(new):,} songs selected, {len(vec):,} embedded so far")
new = new[new["track_id"].isin(vec)].reset_index(drop=True)
Z_new = l2n(np.stack([vec[t] for t in new["track_id"]]).astype(np.float32) - CENTER)

name_col = "track_name" if "track_name" in new else "name"
artist_col = "artist_name" if "artist_name" in new else "artist"
genres = new["artist_genres"].astype(str) if "artist_genres" in new else pd.Series([""] * len(new))
new["functional"] = (genres.str.contains(FUNCTIONAL_GENRES, case=False, regex=True)
                     | new[name_col].astype(str).str.contains(FUNCTIONAL_TITLES, case=False, regex=True))
new["artist_key"] = new[artist_col].map(lead_artist)
print(f"batch {batch}: {len(new):,} songs with a MERT vector | years {int(new.release_year.min())}-{int(new.release_year.max())} "
      f"| popularity median {new.popularity.median():.2f} (catalog median {cat.popularity.median():.2f}) | functional audio {new.functional.mean():.1%}")'''),
    md("""## 3. Who sounds like whom

For every song: its K closest catalog songs by cosine similarity of the style vectors, **other artists only**,
never the song itself, and never functional audio (white noise, sleep sounds). We count how many of those K are hits. For comparison we do the same for 3,000 random
catalog songs that are not hits and 3,000 catalog hits. If sound decided popularity, unpopular songs would mostly
sound like other unpopular songs, and their neighbours would rarely be hits."""),
    code('''def neighbours(Q, q_artist, self_idx=None, k=K, batch=512):
    """Top-k catalog rows by cosine similarity, skipping the query's own artist (and its own row)."""
    art = cat["artist_key"].to_numpy(); func = cat["functional"].to_numpy()
    idx_out = np.zeros((len(Q), k), dtype=np.int64); sim_out = np.zeros((len(Q), k), dtype=np.float32)
    for s in range(0, len(Q), batch):
        S = Q[s:s + batch] @ STYLE.T
        cand = np.argpartition(-S, k + 200, axis=1)[:, :k + 200]               # spare room for skipped rows
        for r in range(len(cand)):
            c = cand[r][np.argsort(-S[r, cand[r]])]
            keep = c[(art[c] != q_artist[s + r]) & ~func[c] & (c != (self_idx[s + r] if self_idx is not None else -1))][:k]
            idx_out[s + r, :len(keep)] = keep; sim_out[s + r, :len(keep)] = S[r, keep]
    return idx_out, sim_out

HIT = (cat["hit"] & ~cat["functional"]).to_numpy()
nb_new, sim_new = neighbours(Z_new, new["artist_key"].to_numpy())
new["hits_in_top10"] = HIT[nb_new].sum(1)
new["top10_similarity"] = sim_new.mean(1)

rng = np.random.default_rng(SEED)
def sample_catalog(mask, n=3000):
    rows = np.flatnonzero(mask); rows = rng.choice(rows, min(n, len(rows)), replace=False)
    nb, _ = neighbours(STYLE[rows], cat["artist_key"].to_numpy()[rows], self_idx=rows)
    return HIT[nb].sum(1)

groups = {
    "unpopular songs (new batch)": new.loc[~new.functional, "hits_in_top10"].to_numpy(),
    "catalog songs that are not hits": sample_catalog(~HIT & ~cat["functional"].to_numpy()),
    "catalog hits": sample_catalog(HIT),
}
summary = pd.DataFrame({g: {"songs": len(v), "mean hits in top 10": v.mean(), f"share with >= {GEM_MIN_HITS} hits": (v >= GEM_MIN_HITS).mean()}
                        for g, v in groups.items()}).T
base = HIT[~cat["functional"].to_numpy()].mean()
print(f"base rate: {base:.1%} of catalog songs (music only) are hits, so a random top 10 holds about {10 * base:.1f}")
summary.round(3)'''),
    code('''fig, ax = plt.subplots(figsize=(8, 4))
bins = np.arange(K + 2) - 0.5
for (g, v), c in zip(groups.items(), ["#8b5cf6", "#9aa0a6", "#02b8cc"]):
    ax.hist(v, bins=bins, density=True, alpha=0.55, label=g, color=c)
ax.set(xlabel=f"hits among the {K} closest-sounding songs (other artists)", ylabel="share of songs",
       title="Do unpopular songs sound like unpopular songs?")
ax.legend(); plt.tight_layout(); plt.savefig(OUT / "hidden_gems_hist.png", dpi=160); plt.show()'''),
    md(f"""## 4. Hidden gems

Unpopular songs (not functional audio) whose closest-sounding songs are mostly hits. Ranked by the number of hits
among the 10 nearest, then by how close they sound. The table always shows at least 50 rows: the gems (at least
`GEM_MIN_HITS` hits) first, then the nearest misses. Play a few before the presentation: the ranking is a
starting point, your ears decide."""),
    code('''cat_name = cat["name"].to_numpy(); cat_artist = cat["artist"].to_numpy(); cat_pop = cat["popularity"].to_numpy()
best_hit = []
for r in range(len(new)):
    h = [j for j in nb_new[r] if HIT[j]]
    j = h[0] if h else nb_new[r][0]
    best_hit.append((cat_name[j], cat_artist[j], round(float(cat_pop[j]) * 100), cat["track_id"].iat[j]))
new[["sounds_like", "sounds_like_artist", "sounds_like_popularity", "sounds_like_id"]] = pd.DataFrame(best_hit)

ranked = new[~new.functional].sort_values(["hits_in_top10", "top10_similarity"], ascending=False)
gems = ranked[ranked.hits_in_top10 >= GEM_MIN_HITS]
cols = [name_col, artist_col, "release_year", "popularity", "hits_in_top10", "sounds_like", "sounds_like_artist", "sounds_like_popularity"]
table = ranked.head(max(len(gems), 50))[cols + ["track_id", "sounds_like_id"]].copy()   # gems first, then the closest calls
table["popularity"] = (table["popularity"] * 100).round().astype(int)
table["spotify"] = "https://open.spotify.com/track/" + table["track_id"]
table["sounds_like_spotify"] = "https://open.spotify.com/track/" + table["sounds_like_id"]
table = table.drop(columns=["track_id", "sounds_like_id"])
print(f"{len(gems):,} of {int((~new.functional).sum()):,} unpopular songs ({len(gems) / max(int((~new.functional).sum()), 1):.1%}) "
      f"have at least {GEM_MIN_HITS} hits among their {K} closest-sounding songs")
table.to_csv(OUT / "hidden_gems.csv", index=False)
table.head(25)'''),
    md("""## 5. Can the audio tell the bottom from the top?

Unpopular songs vs catalog hits **from the same years**, as many hits as unpopular songs (random sample).
Logistic regression, 5-fold cross-validation **grouped by artist**, ROC-AUC (0.5 = coin flip). Three feature sets:
Spotify's audio features, the MERT vectors (64 principal components), and both. Functional audio is left out
(a second line keeps it in, to show how much it inflates the number).

This compares the two ends of the scale, so the AUC is an upper bound on how much sound can separate songs; the
whole-population number (notebook 09 in hit-radar, 0.72 with Spotify's features) is the more general one."""),
    code('''from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score

FEATS = [f for f in ["danceability", "energy", "valence", "acousticness", "instrumentalness", "speechiness", "tempo"]
         if f in new.columns and f in cat.columns]

def separation(keep_functional):
    low = new if keep_functional else new[~new.functional]
    y0, y1 = int(low.release_year.min()), int(low.release_year.max())
    hit_rows = np.flatnonzero(HIT & cat.release_year.between(y0, y1).to_numpy())
    hit_rows = rng.choice(hit_rows, min(len(low), len(hit_rows)), replace=False)
    tab = pd.concat([low[FEATS].reset_index(drop=True), cat.iloc[hit_rows][FEATS].reset_index(drop=True)])
    Z = np.vstack([Z_new[low.index.to_numpy()], STYLE[hit_rows]])
    y = np.r_[np.zeros(len(low)), np.ones(len(hit_rows))]
    groups = np.r_[low["artist_key"].to_numpy(), cat["artist_key"].to_numpy()[hit_rows]]
    sets = {"Spotify audio features": tab.to_numpy(dtype=float),
            "MERT audio (64 PCs)": Z,
            "both": np.hstack([tab.to_numpy(dtype=float), Z])}
    row = {}
    for name, X in sets.items():
        X = np.nan_to_num(X)
        oof = np.zeros(len(y))
        for tr, te in GroupKFold(5).split(X, y, groups):
            steps = [StandardScaler()] + ([PCA(64, random_state=SEED)] if name != "Spotify audio features" else [])
            m = make_pipeline(*steps, LogisticRegression(max_iter=2000)).fit(X[tr], y[tr])
            oof[te] = m.predict_proba(X[te])[:, 1]
        row[name] = roc_auc_score(y, oof)
    row["songs per side"] = len(low)
    return row

sep = pd.DataFrame({"music only": separation(False), "with functional audio": separation(True)}).T
sep.round(3)'''),
    md("## 6. Save"),
    code('''summary_out = {
    "batch": batch, "songs": int(len(new)), "functional": int(new.functional.sum()),
    "gems": int(len(gems)), "gem_rule": f">= {GEM_MIN_HITS} hits among {K} nearest (other artists)",
    "groups": summary.round(4).to_dict(orient="index"),
    "separation_auc": sep.round(4).to_dict(orient="index"),
}
json.dump(summary_out, open(OUT / "hidden_gems_summary.json", "w"), indent=2, default=float)
if not TEST_DATA:
    for f in ["hidden_gems.csv", "hidden_gems_summary.json", "hidden_gems_hist.png"]:
        with open(OUT / f, "rb") as fh:
            cc.upload_blob(f"curated/results/{f}", fh, overwrite=True)
        print("uploaded curated/results/" + f)
print(json.dumps(summary_out, indent=2, default=float)[:1500])'''),
    md("""## How to read it

- **Section 3.** If unpopular songs' top 10s hold about as many hits as catalog songs' top 10s, then sounding like
  a hit does not stop a song from being ignored: *sound alike, not heard alike*.
- **Section 4.** The table is the evidence you can play. Pick two or three gems you agree with by ear.
- **Section 5.** A high AUC means the bottom of the charts still *sounds* different from the top on average
  (sound gets a song into the room), consistent with notebook 09; the gems are the exceptions.
- **Limits.** ~5,000 songs, one crawl, popularity is today's streams, genre-free similarity from frozen MERT
  (the demo's style vectors), and "hit" is relative to our popular catalog."""),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                                "language_info": {"name": "python"}})
out = ROOT / "notebooks" / "stage5_hidden_gems.ipynb"
nbf.write(nb, out)
print("wrote", out)
