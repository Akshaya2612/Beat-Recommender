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

## Get the data (embeat)

The dataset is gated on Hugging Face, so you need an account and access:

1. Open https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks, click the access button, and accept the terms (license CC BY-NC 4.0).
2. Create a read token at https://huggingface.co/settings/tokens.
3. With your environment active, log in:
   ```bash
   hf auth login
   ```
   Or set the environment variable `HF_TOKEN` to your token.
4. Download the raw parquet files (about 9.5 GB, stored in `data/raw/embeat/`, only once):
   ```bash
   python -m hitradar.data.download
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
notebooks/                 exploration notebooks (start with poc.ipynb)
docs/data_sources.md       licenses and terms for every dataset
environment.yml            conda environment (Option B)
pyproject.toml             package metadata and dependencies
src/hitradar/config.py     config and path helpers
src/hitradar/data/         download and load
tests/                     pytest tests
data/                      local data, not versioned
```

## License

Code: MIT (see `LICENSE`). Datasets keep their own licenses (see `docs/data_sources.md`).
