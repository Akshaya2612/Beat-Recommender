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
   pytest
   ```

### Option B: Anaconda

If you already use Anaconda or Miniconda:

```bash
git clone https://github.com/Thiago-whatever/hit-radar.git
cd hit-radar
conda env create -f environment.yml
conda activate hitradar
pytest
```

## Build the data

Work through these parts in order. Everything is built locally from public sources. No processed data is shared through the repository, so each person does this once.

### 1. Environment

Finish one of the setup options above (Option A or Option B) before continuing.

### 2. Hugging Face access for embeat (required first)

embeat is gated, so nothing can be downloaded until this is done:

1. Open https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks, click the access button, and accept the terms (license CC BY-NC 4.0).
2. Create a read token at https://huggingface.co/settings/tokens.
3. With your environment active, log in with `hf auth login`, or set the environment variable `HF_TOKEN` to your token.

### 3. Build the data: choose one option

**Option 1: one command (runs everything).** With the environment active:

```bash
python -m hitradar.pipeline
```

This runs the tests, downloads embeat and Genius, and builds the lyrics table. Each step is safe to re-run. Use `--skip-tests` to skip the tests, or `--force` to rebuild the lyrics. The first run takes a while: about 12 GB of downloads, then 5 to 10 minutes for the lyrics build.

**Option 2: step by step.** Run these in order, with the environment active:

```bash
python -m hitradar.data.download      # embeat and Genius raw files, about 12 GB, once
python -m hitradar.data.lyrics        # matches lyrics to tracks, 5 to 10 minutes
pytest                                # optional check; the tests should pass
```

The lyrics step writes `data/processed/lyrics.parquet` (about 1.6 GB). That file is local and is not committed. Notebooks that use lyrics, such as `notebooks/poc_2021_lyrics.ipynb`, need it, and `load_lyrics()` raises an error if it is missing.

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

## Project layout

```
configs/data.yaml          data source settings
notebooks/                 proof-of-concept notebooks (poc.ipynb, poc_2021_lyrics.ipynb)
docs/data_sources.md       licenses and terms for every dataset
environment.yml            conda environment (Option B)
pyproject.toml             package metadata and dependencies
src/hitradar/config.py     config and path helpers
src/hitradar/data/         download, normalize, lyrics matching, load
tests/                     pytest tests
data/                      local data, not versioned
```

## License

Code: MIT (see `LICENSE`). Datasets keep their own licenses (see `docs/data_sources.md`).
