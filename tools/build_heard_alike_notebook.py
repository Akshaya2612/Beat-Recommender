"""Builds notebooks/heard_alike.ipynb: the direct test of "do songs that sound alike get heard alike?".

A standalone notebook. It does not touch the stage 4 notebook, Azure, the model or the Space. It only
DOWNLOADS the finished demo files from the private Hugging Face model repo (index.faiss, catalog.parquet,
blend.json, style.npy), runs on a free Colab CPU in a few minutes, and prints the numbers for the deck.

    python tools/build_heard_alike_notebook.py
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "heard_alike.ipynb"
cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s.strip()))


def code(s):
    cells.append(nbf.v4.new_code_cell(s.strip()))


md("""
<a href="https://colab.research.google.com/github/Akshaya2612/Beat-Recommender/blob/main/notebooks/heard_alike.ipynb" target="_parent"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a>

# Sound alike, heard alike?

The direct test of the project's question, using the finished model. For each song we take its **10 closest-sounding
songs by other artists** (the same score the demo uses) and ask: is a song's popularity mirrored by the popularity of
the songs that sound like it?

Two comparisons keep it honest:

- **Random songs**: the floor. Any random 10 songs.
- **Same shelf**: 10 random songs of the same genre and the same decade, by other artists. If songs that sound alike
  were heard alike only because of genre and era, sound-alikes would do no better than this.

Popularity is a song's position among the catalog's songs **of the same release year** (0 = least played,
1 = most played), so old and new songs compare fairly. A **hit** is the top 10% of its decade, as on the deck's hit slide.

**Runs on a CPU** (Runtime → Change runtime type → CPU is fine). It only downloads the demo files from the private
Hugging Face model repo; nothing is uploaded or changed anywhere.
""")

code("""
import os, subprocess, sys
if not os.environ.get("HEARD_ALIKE_TEST_DATA"):   # the repo's tests already have these
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faiss-cpu", "polars", "huggingface_hub", "scipy"],
                   check=True)
""")

code("""
import os, re, json, unicodedata
from pathlib import Path
import numpy as np
import polars as pl
import faiss
from scipy.stats import spearmanr

HF_REPO = "akshayaGPT/beat-recommender-stage4"      # the demo's model repo (private)
N_QUERIES = 30_000                                  # songs to test; all 273,676 also works, just slower
SEED = 510
TEST_DATA = os.environ.get("HEARD_ALIKE_TEST_DATA")  # used only by the repo's tests (a tiny fake catalog)


def get_secret_quiet(name):
    # Colab Secrets, Kaggle Secrets or an environment variable; raises if none has it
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
    value = (value or os.environ.get(name) or "").strip()
    if not value:
        raise KeyError(name)
    return value


if TEST_DATA:
    files = {p.name: str(p) for p in Path(TEST_DATA).iterdir()}
else:
    from huggingface_hub import hf_hub_download, login, notebook_login
    try:
        login(token=get_secret_quiet("HF_TOKEN"))
        print("logged in with the HF_TOKEN secret")
    except Exception:
        notebook_login()   # paste a read token in the box, then run this cell again
""")

code("""
if not TEST_DATA:
    files = {}
    for name in ["index.faiss", "catalog.parquet", "blend.json", "style.npy"]:
        try:
            files[name] = hf_hub_download(HF_REPO, name)
            print("downloaded", name)
        except Exception as e:
            print("skipped", name, "-", type(e).__name__)
assert "index.faiss" in files and "catalog.parquet" in files, "log in above first (the model repo is private)"
""")

md("""
## 1. Load the catalog and the model's vectors
""")

code("""
index = faiss.read_index(files["index.faiss"])
GROOVE = index.reconstruct_n(0, index.ntotal).astype(np.float32)        # head v2, one unit vector per song
cat = pl.read_parquet(files["catalog.parquet"])
assert len(cat) == len(GROOVE), "catalog and index don't line up"

BLEND = json.load(open(files["blend.json"])) if "blend.json" in files else {}
ALPHA = float(BLEND.get("alpha_style", 0.0))
STYLE = np.load(files["style.npy"]) if ALPHA > 0 and "style.npy" in files else None
if STYLE is None:
    ALPHA = 0.0
print(f"{len(cat):,} songs | score = {ALPHA} x style + {1 - ALPHA:.1f} x groove (the demo's blend)")

REMAKE = re.compile(r"karaoke|cover|tribute|instrumental|made famous|in the style of|originally performed|"
                    r"backing track|lullaby|8 ?bit|piano version|music box|sped up|slowed|nightcore|"
                    r"reverb|acapella|a cappella|remix|rendition|workout", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\\s*[\\(\\[].*?[\\)\\]]", "", s)      # drop "(feat. ...)", "[Remastered]"
    s = re.sub(r"\\s+-\\s+.*$", "", s)                 # drop " - Radio Edit"
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


name_col = "name" if "name" in cat.columns else "track_name"
cat = cat.with_row_index("row").with_columns(
    pl.col("artist").map_elements(norm, return_dtype=pl.Utf8).alias("artist_n"),
    pl.col(name_col).map_elements(norm, return_dtype=pl.Utf8).alias("title_n"),
    pl.col(name_col).cast(pl.Utf8).str.contains("(?i)" + REMAKE.pattern).fill_null(False).alias("remake"),
    (pl.col("release_year") // 10 * 10).alias("decade"),
)
# Popularity as a position among the same year's songs (0 = least played, 1 = most played)
cat = cat.with_columns(
    ((pl.col("popularity").rank("average").over("release_year") - 0.5)
     / pl.col("popularity").count().over("release_year")).alias("pop_pct"),
    (pl.col("popularity").rank("average", descending=True).over("decade")
     <= 0.1 * pl.col("popularity").count().over("decade")).alias("hit"),
)
P = cat["pop_pct"].to_numpy()
HIT = cat["hit"].to_numpy()
ART = cat["artist_n"].to_numpy()
TITLE = cat["title_n"].to_numpy()
REM = cat["remake"].to_numpy()
GENRE = cat["genre"].fill_null("other").to_numpy()
DEC = cat["decade"].to_numpy()
print(f"hits: {HIT.mean():.1%} of songs | remakes / covers left out as neighbours: {REM.sum():,}")
""")

md("""
## 2. The 10 closest-sounding songs by other artists

Same score as the demo (style + groove blend), from the 200 closest by groove. Same artist, same title (covers,
re-releases) and remakes (karaoke, remixes, sped-up versions) are skipped, so a hit's neighbours are other artists'
songs, not copies of the hit.
""")

code("""
rng = np.random.default_rng(SEED)
Q = np.sort(rng.choice(len(cat), size=min(N_QUERIES, len(cat)), replace=False))
K, CAND = 10, min(200, len(cat))

_, cand = index.search(GROOVE[Q], CAND)
NB = np.full((len(Q), K), -1)
SIM = np.full((len(Q), K), np.nan)
for j, (q, c) in enumerate(zip(Q, cand)):
    c = c[c >= 0]
    s = GROOVE[c] @ GROOVE[q]
    if STYLE is not None:
        s = ALPHA * (STYLE[c].astype(np.float32) @ STYLE[q].astype(np.float32)) + (1 - ALPHA) * s
    ok = (ART[c] != ART[q]) & (TITLE[c] != TITLE[q]) & ~REM[c]
    c, s = c[ok], s[ok]
    top = np.argsort(-s)[:K]
    NB[j, :len(top)], SIM[j, :len(top)] = c[top], s[top]
full = (NB >= 0).all(1)
Q, NB, SIM = Q[full], NB[full], SIM[full]
print(f"{len(Q):,} songs with 10 sound-alikes by other artists (median similarity {np.median(SIM):.2f})")
""")

md("""
## 3. Two comparison groups: random songs, and the same shelf (genre + decade)
""")

code("""
def random_neighbours(Q, keyfn, rng):
    # 10 random songs by other artists; with keyfn, only songs that share keyfn(i) with the query
    out = np.full((len(Q), K), -1)
    shelf = {}
    if keyfn:
        for i in range(len(cat)):
            shelf.setdefault(keyfn(i), []).append(i)
        shelf = {k: np.array(v) for k, v in shelf.items()}
    for j, q in enumerate(Q):
        pool = shelf[keyfn(q)] if keyfn else None
        picks = []
        for _ in range(20):                                   # draw until 10 songs by other artists
            draw = rng.choice(pool, size=3 * K) if keyfn else rng.integers(0, len(cat), size=3 * K)
            picks += [int(i) for i in draw if ART[i] != ART[q] and i != q]
            if len(picks) >= K:
                break
        if len(picks) >= K:
            out[j] = picks[:K]
    return out


RAND = random_neighbours(Q, None, np.random.default_rng(SEED + 1))
SHELF = random_neighbours(Q, lambda i: (GENRE[i], DEC[i]), np.random.default_rng(SEED + 2))
GENRE_ANY = random_neighbours(Q, lambda i: GENRE[i], np.random.default_rng(SEED + 3))   # for the era check
keep = (RAND >= 0).all(1) & (SHELF >= 0).all(1) & (GENRE_ANY >= 0).all(1)
Q, NB, SIM, RAND, SHELF, GENRE_ANY = Q[keep], NB[keep], SIM[keep], RAND[keep], SHELF[keep], GENRE_ANY[keep]
GROUPS = {"Sound-alikes (our model)": NB, "Same genre + decade": SHELF, "Random songs": RAND}
print(f"{len(Q):,} songs in the comparison")
""")

md("""
## 4. Does a song's popularity match the popularity of songs that sound like it?

Spearman correlation between a song's popularity and the average popularity of its 10 neighbours, with a 95%
bootstrap interval (1,000 resamples of the songs). 1 = sound-alikes are exactly as popular; 0 = no relation.
""")

code("""
def corr_ci(x, y, n_boot=1000, seed=SEED):
    r = spearmanr(x, y).statistic
    b = np.random.default_rng(seed)
    boots = [spearmanr(x[i], y[i]).statistic for i in (b.integers(0, len(x), len(x)) for _ in range(n_boot))]
    return r, np.percentile(boots, 2.5), np.percentile(boots, 97.5)


rows = []
for label, G in GROUPS.items():
    r, lo, hi = corr_ci(P[Q], P[G].mean(1))
    rows.append({"neighbours": label, "spearman": round(r, 3), "ci_low": round(lo, 3), "ci_high": round(hi, 3)})
corr = pl.DataFrame(rows)
print(corr)
""")

md("""
## 5. Hits and the songs that sound like them

For each hit: how many of its 10 sound-alikes are hits too, and how many sit in the **bottom half** of their own year.
""")

code("""
h = HIT[Q]
hit_rows = []
for label, G in GROUPS.items():
    hit_rows.append({
        "neighbours": label,
        "hits among a hit's 10 neighbours": round(float(HIT[G[h]].mean()), 3),
        "hits among a non-hit's 10 neighbours": round(float(HIT[G[~h]].mean()), 3),
        "share of a hit's neighbours in the bottom half": round(float((P[G[h]] < 0.5).mean()), 3),
        "hits with 3+ neighbours in the bottom half": round(float(((P[G[h]] < 0.5).sum(1) >= 3).mean()), 3),
    })
hits_tbl = pl.DataFrame(hit_rows)
print(f"{h.sum():,} hits tested (base rate {HIT.mean():.1%})")
print(hits_tbl.to_pandas().set_index("neighbours").T.to_string())
""")

md("""
## 6. The picture: popularity of a song vs popularity of its neighbours

Songs grouped into ten equal bins by their own popularity. If sound-alikes were heard alike, the teal line would
follow the diagonal. Flat means sounding like a hit doesn't make you one.
""")

code("""
import matplotlib.pyplot as plt

bins = np.minimum((P[Q] * 10).astype(int), 9)
curve = {label: [float(P[G[bins == b]].mean()) for b in range(10)] for label, G in GROUPS.items()}
x = [(b + 0.5) / 10 for b in range(10)]
fig, ax = plt.subplots(figsize=(6.5, 4.2))
ax.plot([0, 1], [0, 1], ls=":", c="grey", lw=1, label="Heard exactly alike")
for (label, ys), c in zip(curve.items(), ["#02b8cc", "#8b5cf6", "#8a8f98"]):
    ax.plot(x, ys, marker="o", c=c, label=label)
ax.set_xlabel("A song's popularity (position in its year)")
ax.set_ylabel("Average popularity of its 10 neighbours")
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.legend(frameon=False, fontsize=9)
ax.set_title("Sound alike, heard alike?")
plt.tight_layout(); plt.show()
""")

md("""
## 7. Does the model hear the decade?

The sound of a genre changes over time (1985 pop is not 2023 pop). If the model hears that, a song's sound-alikes
should come from its own decade more often than random songs of the **same genre from any decade** would. Then the
same for **pop songs only**: are their sound-alikes held together more by decade or by genre?
""")

code("""
same_dec = lambda G: float((DEC[G] == DEC[Q][:, None]).mean())
same_gen = lambda G, m=slice(None): float((GENRE[G[m]] == GENRE[Q[m]][:, None]).mean())
ERA_GROUPS = {"Sound-alikes (our model)": NB, "Same genre, any decade": GENRE_ANY, "Random songs": RAND}
era = pl.DataFrame([{"neighbours": k, "same decade": round(same_dec(G), 3), "same genre": round(same_gen(G), 3)}
                    for k, G in ERA_GROUPS.items()])
print(era)
pop = GENRE[Q] == "pop"
pop_dec = float((DEC[NB[pop]] == DEC[Q[pop]][:, None]).mean()) if pop.any() else float("nan")
pop_gen = same_gen(NB, pop) if pop.any() else float("nan")
print(f"\\npop songs tested: {pop.sum():,} | their sound-alikes: {pop_dec:.0%} same decade, {pop_gen:.0%} also pop")
""")

md("""
**Demo picks.** Popular pop songs from the 1980s and the 2020s whose sound-alikes stay in their own decade.
Play one of each in the demo: the neighbours should change era with the song. Try them before the talk.
""")

code("""
nm, ar, yr = cat[name_col].to_list(), cat["artist"].to_list(), cat["release_year"].to_list()
for d in (1980, 2020):
    m = np.where(pop & (DEC[Q] == d) & (P[Q] > 0.8))[0]
    m = m[np.argsort(-(DEC[NB[m]] == d).sum(1))][:5]
    print(f"--- {d}s pop")
    for j in m:
        q = Q[j]
        print(f"{nm[q]} - {ar[q]} ({yr[q]}): {int((DEC[NB[j]] == d).sum())}/10 sound-alikes from the {d}s, e.g. "
              + "; ".join(f"{nm[n]} - {ar[n]} ({yr[n]})" for n in NB[j][:3]))
""")

md("""
## 8. Same artist: the Blank Space test

Play *Blank Space* and Taylor Swift's own songs come back, some of which only fans know. So within one artist, do
songs that sound alike get heard alike? For each song by an artist with 5+ songs in the catalog: its **2 closest-sounding
songs by the same artist** vs **2 random songs by the same artist**.
""")

code("""
by_artist = {}
for i, a in enumerate(ART):
    by_artist.setdefault(a, []).append(i)
rng2 = np.random.default_rng(SEED + 4)
own, close, rand_sib = [], [], []
for q in Q:
    sib = np.array([i for i in by_artist[ART[q]] if i != q and TITLE[i] != TITLE[q] and not REM[i]])
    if len(sib) < 4:
        continue
    s = GROOVE[sib] @ GROOVE[q]
    if STYLE is not None:
        s = ALPHA * (STYLE[sib].astype(np.float32) @ STYLE[q].astype(np.float32)) + (1 - ALPHA) * s
    own.append(q); close.append(sib[np.argsort(-s)[:2]]); rand_sib.append(rng2.choice(sib, 2, replace=False))
own = np.array(own, dtype=int)
close, rand_sib = np.array(close, dtype=int).reshape(-1, 2), np.array(rand_sib, dtype=int).reshape(-1, 2)
assert len(own) > 10, "too few artists with 5+ songs for this check"
sib_sound = spearmanr(P[own], P[close].mean(1)).statistic
sib_rand = spearmanr(P[own], P[rand_sib].mean(1)).statistic
hit_own = HIT[own]
sib_not_hit = float((~HIT[close[hit_own]]).mean()) if hit_own.any() else float("nan")
print(f"{len(own):,} songs by artists with 5+ songs")
print(f"popularity correlation with its 2 closest-sounding same-artist songs: {sib_sound:.2f} "
      f"(2 random same-artist songs: {sib_rand:.2f})")
print(f"for a hit, share of its 2 closest-sounding same-artist songs that are NOT hits: {sib_not_hit:.0%}")
""")

md("""
## 9. Examples for the talk: hits and their least-played sound-alike

The most popular songs tested, each with the least-played of its 10 closest-sounding songs by other artists.
Listen to a few before using one on stage: the model is good, not perfect.
""")

code("""
top = np.argsort(-P[Q] - HIT[Q])[:40]
ex = []
for j in top:
    q = Q[j]
    k = int(np.argmin(P[NB[j]]))
    n = NB[j, k]
    ex.append({"hit": f"{nm[q]} - {ar[q]} ({yr[q]})", "sounds like": f"{nm[n]} - {ar[n]} ({yr[n]})",
               "similarity": round(float(SIM[j, k]), 2), "its popularity in its year": round(float(P[n]), 2)})
examples = pl.DataFrame(ex)
with pl.Config(fmt_str_lengths=60, tbl_rows=40, tbl_width_chars=200):
    print(examples)
""")

md("""
## 10. Numbers for the deck

Copy everything this cell prints and send it to Claude (or paste it into `web/src/deck/stats.ts` in hit-radar,
replacing the `heardAlike` block). The CSVs are saved next to the notebook in case you want them.
""")

code("""
c = {r["neighbours"]: r for r in corr.to_dicts()}
t = {r["neighbours"]: r for r in hits_tbl.to_dicts()}
S, H, R = "Sound-alikes (our model)", "Same genre + decade", "Random songs"
block = {
    "pending": False,
    "songs": int(len(Q)),
    "hits": int(h.sum()),
    "spearman": {"sound": c[S]["spearman"], "shelf": c[H]["spearman"], "random": c[R]["spearman"]},
    "spearmanCi": {"sound": [c[S]["ci_low"], c[S]["ci_high"]], "shelf": [c[H]["ci_low"], c[H]["ci_high"]]},
    "hitNeighboursAreHits": {"sound": t[S]["hits among a hit's 10 neighbours"],
                             "shelf": t[H]["hits among a hit's 10 neighbours"],
                             "random": t[R]["hits among a hit's 10 neighbours"]},
    "hitNeighboursBottomHalf": t[S]["share of a hit's neighbours in the bottom half"],
    "hitsWith3BottomHalf": t[S]["hits with 3+ neighbours in the bottom half"],
    "era": {"sameDecade": {"sound": era[0, "same decade"], "genreAnyDecade": era[1, "same decade"],
                           "random": era[2, "same decade"]},
            "popSameDecade": round(pop_dec, 3), "popSameGenre": round(pop_gen, 3), "popSongs": int(pop.sum())},
    "siblings": {"songs": int(len(own)), "spearmanSound": round(float(sib_sound), 3),
                 "spearmanRandom": round(float(sib_rand), 3), "hitSiblingsNotHits": round(sib_not_hit, 3)},
    "curve": [{"bin": f"{b * 10}-{b * 10 + 10}%", "sound": round(curve[S][b], 3), "shelf": round(curve[H][b], 3),
               "random": round(curve[R][b], 3)} for b in range(10)],
}
print("export const heardAlike = " + json.dumps(block, indent=2) + ";")
corr.write_csv("heard_alike_correlation.csv"); hits_tbl.write_csv("heard_alike_hits.csv")
examples.write_csv("heard_alike_examples.csv")
""")

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["colab"] = {"provenance": []}
nbf.write(nb, OUT)
print("wrote", OUT.relative_to(ROOT))
