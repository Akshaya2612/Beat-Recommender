# hit-radar

Class machine-learning project (non-commercial). The base data is the full embeat track table, loaded lazily from Hugging Face.

## Setup

You need Python 3.10 or newer. Pick one option.

### Option A: Python venv (recommended, no extra tools)

1. Install Python 3.12 from https://www.python.org/downloads/. On Windows, check "Add python.exe to PATH" in the installer.
2. Clone the repository (default branch: `main`):
   ```bash
   git clone https://github.com/Thiago-whatever/hit-radar.git
   cd hit-radar
   ```
3. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   ```
   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - macOS / Linux: `source .venv/bin/activate`
4. Install the project and its dev tools:
   ```bash
   python -m pip install -e ".[dev]"
   ```
5. Check that the tests pass:
   ```bash
   python -m pytest
   ```

### Option B: Anaconda

If you already use Anaconda or Miniconda:

```bash
git clone https://github.com/Thiago-whatever/hit-radar.git
cd hit-radar
conda env create -f environment.yml
conda activate hitradar
python -m pytest
```

## Build the data

Work through these parts in order. Everything is built locally from public sources. No processed data is shared through the repository, so each person does this once.

### 1. Environment

Finish one of the setup options above (Option A or Option B) before continuing.

### 2. Hugging Face access (required first)

embeat and GigaMIDI are gated, so nothing can be downloaded until this is done:

1. Open https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks, click the access button, and accept the terms (license CC BY-NC 4.0).
2. Open https://huggingface.co/datasets/Metacreation/GigaMIDI and accept its terms too (license CC BY-NC 4.0).
3. Create a read token at https://huggingface.co/settings/tokens.
4. With your environment active, log in with `hf auth login`, or set the environment variable `HF_TOKEN` to your token.

### 3. Build the data: choose one option

**Option 1: one command (runs everything).** With the environment active:

```bash
python -m hitradar.pipeline
```

This runs the tests, downloads embeat, Genius and GigaMIDI, and builds the lyrics and MIDI links. Each step is safe to re-run. Use `--skip-tests` to skip the tests, or `--force` to rebuild the lyrics and MIDI links. The first run takes a while: about 21 GB of downloads, then 5 to 10 minutes for the lyrics build.

**Option 2: step by step.** Run these in order, with the environment active:

```bash
python -m hitradar.data.download      # embeat, Genius and GigaMIDI raw files, about 21 GB, once
python -m hitradar.data.lyrics        # matches lyrics to tracks, 5 to 10 minutes
python -m hitradar.data.midi          # links MIDI files to tracks, about a minute
python -m pytest                       # optional check; the tests should pass
```

The lyrics step writes `data/processed/lyrics.parquet` (about 1.6 GB), and the MIDI step writes `data/processed/midi_matches.parquet`. Both files are local and are not committed. Notebooks that use them, such as `notebooks/poc_2021_lyrics.ipynb` and `notebooks/poc_midi.ipynb`, need them, and `load_lyrics()` or `load_midi_matches()` raise an error if they are missing.

Then open the notebooks with `jupyter lab`.

A track gets lyrics only when its normalized title **and** artist match exactly. Title alone gives false matches, for example two different songs called "Sympathy". On the full table, 2,419,492 of 45,059,660 tracks (5.37%) matched. Lyrics cover about 6% of 2021 tracks, the last year with a useful amount; coverage drops to 2.5% in 2022 and below 1% from 2023 on. Some Genius entries contain only a snippet.

Load them with `load_lyrics()` and join on `track_id`:

```python
from hitradar.data.load import load_lyrics

lyrics = load_lyrics()   # genius_title, genius_artist, genius_year, genius_tag, lyrics
```

## Open the table and choose columns

The full table has 45 million rows. **Do not convert the whole table to pandas**: it will not fit in memory. `load_embeat()` opens the files lazily, so it is fast and uses almost no memory:

```python
from hitradar.data.load import load_embeat

ds = load_embeat()
print(ds.count_rows())    # number of tracks
print(ds.schema.names)    # all column names; pick the ones you need

df = ds.to_table(columns=["track_id", "track_name"]).to_pandas()
```

Rules for working with it:
- Always pass `columns=[...]` with only the columns you need.
- Filter rows before converting to pandas, for example with `ds.to_table(columns=[...], filter=...)`.
- If you need a large sample, read it in batches with `ds.to_batches(columns=[...])`.

Jupyter and the notebook kernel (`ipykernel`) are installed by the `dev` extra, so they come with the setup above. Start Jupyter from the activated environment with `jupyter lab`.

In VS Code, select the same environment as the notebook kernel (`.venv` for Option A, `hitradar` for Option B).

## MIDI for matched tracks (GigaMIDI)

Some embeat tracks have a MIDI file in [GigaMIDI](https://huggingface.co/datasets/Metacreation/GigaMIDI). The link comes from the Spotify IDs in GigaMIDI's metadata, and each link gets a confidence level:

- **`title+artist`**: the MIDI title and artist match the track. Higher confidence.
- **`id only`**: only the Spotify ID matches. These are often covers, karaoke versions, other performances of the same piece, and sometimes the wrong recording.

In a 25-pair manual sample, most links pointed to the same piece or song, but a few pointed to a different artist or a karaoke version. Of the 13,010 tracks with a link, 3,190 (25%) are `title+artist` and 9,820 are `id only`. Treat `id only` links as weak.

**Attribution and license.** GigaMIDI is CC BY-NC 4.0, for non-commercial research and education only. Cite it as:

> Lee, K. J. M., Ens, J., Adkins, S., Sarmento, P., Barthet, M., & Pasquier, P. (2025). *The GigaMIDI Dataset with Features for Expressive Music Performance Detection.* Transactions of the International Society for Music Information Retrieval (TISMIR), 8(1), 1–19. https://transactions.ismir.net/articles/10.5334/tismir.203

Load the links and render a MIDI file:

```python
from hitradar.data.load import load_midi_matches
from hitradar.data.midi import find_midi_bytes

links = load_midi_matches()   # track_id, track_name, artist_name, md5, midi_title, midi_artist, midi_score, match_level
data = find_midi_bytes(links["md5"][0].as_py())   # raw MIDI bytes
```

`notebooks/poc_midi.ipynb` renders the full MIDI file of the most popular high-confidence links to WAV with `pretty_midi`. In a sample of 30 high-confidence links, the median MIDI length was 3.6 minutes, but some files are only fragments (for example, about 1 minute). The MIDI is not verified against the original recording, and the synthesized sound is simple. It is good for checking that the match is right, not for judging the music.

## MIDI via the Million Song Dataset (MSD)

A third MIDI source links embeat tracks to the [Lakh MIDI Dataset](https://colinraffel.com/projects/lmd/) through the [Million Song Dataset](http://millionsongdataset.com/). Two fuzzy hops:

1. embeat track to MSD song: exact match on normalized title and artist (the same rule as lyrics).
2. MSD song to a LMD-matched MIDI file: LMD's own match score; the best file per song is kept.

A check of 200 random links put the link quality at about 95%, and most errors came from versions or songs with the same title. These links are a lower-confidence source than GigaMIDI.

```bash
python -m hitradar.data.msd download   # about 2.2 GB: MSD metadata, match scores, LMD archive
python -m hitradar.data.msd            # builds data/processed/msd_matches.parquet (several minutes)
```

Or run `python -m hitradar.pipeline`, which does both. The result has 114,064 tracks, one row each. Load it with `load_msd_matches()`.

## Subsets: lyrics, MIDI, both, or neither

`hitradar.data.subsets` splits the embeat tracks by which extra data they have. Nothing is copied: `load_subset()` returns a lazy scanner over the embeat rows.

```python
from hitradar.data.subsets import coverage, load_subset

print(coverage())                              # row count per subset
table = load_subset("both", columns=["track_id", "track_name"]).to_table()
```

Subsets: `all`, `lyrics`, `midi`, `both`, `lyrics_only`, `midi_only`, `neither`. Run `python -m hitradar.data.subsets` to print the counts.

| Subset | Rows | Share |
|---|---:|---:|
| all | 45,059,660 | 100.00% |
| lyrics (any MIDI) | 2,419,492 | 5.37% |
| midi (any lyrics, GigaMIDI or MSD) | 126,055 | 0.28% |
| both | 74,737 | 0.17% |
| lyrics_only | 2,344,755 | 5.20% |
| midi_only | 51,318 | 0.11% |
| neither | 42,588,850 | 94.52% |

The `midi` subsets now include MSD links (see below). The MSD links overlap lyrics a lot, because both use the same title and artist key, so popular songs with lyrics also tend to match MSD.

## Data analysis notebooks (metadata only)

Analysis of the whole table and of the subsets using only metadata (Spotify audio features, popularity, year, artist genres). Run them in order (each ends with *Findings*: a plain "In short" and an "In detail" part); they are already executed, so you can read the results without running anything.

| Notebook | What it answers |
|---|---|
| `01_eda.ipynb` | Distributions, data quality, genres, duplicates, and how the lyrics / MIDI subsets differ from the whole table |
| `02_pca.ipynb` | PCA on the whole table and per subset: what the components mean, whether subsets share the same structure |
| `03_clustering.ipynb` | K-means / GMM / Ward: how many clusters, what they are, how stable they are |
| `04_similarity_playlists.ipynb` | Nearest-neighbour similarity, a 0-100 similarity score, playlists, and how to evaluate them without labels |
| `05_models_and_proposals.ipynb` | Popularity baseline, supervised embedding experiment, and the list of proposed models |
| `06_lyrics_llm.ipynb` | What lyrics add beyond metadata, a 48-song LLM labelling pilot, cost estimate, and whether it helps similarity / hit prediction |
| `07_running_playlist_poc.ipynb` | POC: "a running playlist at 5:30 min/km" turned into a playlist (parse, pace to cadence, tempo match, arc), plus a check of how reliable the tempo is |
| `08_audio_vs_midi.ipynb` | How well the audio of a song matches its real MIDI (tempo, drum pattern, pitch classes), for the 6,198 songs that have both. Uses the output of `hitradar.audio_vs_midi` instead of metadata only |
| `09_embeat_story.ipynb` | The whole Embeat table (45 M tracks) as a data story: what each source adds, how few songs have lyrics, MIDI and audio, why the audio crawl is the top of each era, an era-relative hit definition, and how much sound alone can predict. Built on `hitradar.population` (needs the crawl manifest from the shared Azure container the first time) |

To run them you need the data built as described above (`python -m hitradar.pipeline`, at least embeat plus the lyrics and MIDI links), and the dev dependencies (`python -m pip install -e ".[dev]"`, which now includes scikit-learn, scipy and seaborn). The first run of each notebook creates cached random samples in `data/processed/analysis/` (a few minutes in total, not versioned); later runs are fast. Shared code lives in `src/hitradar/analysis.py`. Notebook 06 uses `src/hitradar/llm_lyrics.py` and notebook 07 uses `src/hitradar/playlist_poc.py`.

The LLM parts are optional and were **not run against the API** in the notebooks (they use the stored 48-song pilot labels in `notebooks/assets/llm_lyrics_pilot.json`, which contain labels only, no lyric text). To run them yourself: `python -m pip install -e ".[llm]"` and set `ANTHROPIC_API_KEY`. Lyrics are copyrighted text; check the project terms before sending them to a third-party API.

## Project layout

```
configs/data.yaml          data source settings
notebooks/                 proof-of-concept notebooks (poc*.ipynb) and the data analysis notebooks (01 to 09)
docs/data_sources.md       licenses and terms for every dataset
environment.yml            conda environment (Option B)
pyproject.toml             package metadata and dependencies
src/hitradar/config.py     config and path helpers
src/hitradar/data/         download, normalize, lyrics and MIDI matching, load
src/hitradar/analysis.py   samples and metadata feature matrix shared by the analysis notebooks
src/hitradar/llm_lyrics.py LLM lyric labelling (optional, needs the llm extra)
src/hitradar/playlist_poc.py running-playlist proof of concept
tests/                     pytest tests
data/                      local data, not versioned
```

## License

Code: MIT (see `LICENSE`). Datasets keep their own licenses (see `docs/data_sources.md`).
