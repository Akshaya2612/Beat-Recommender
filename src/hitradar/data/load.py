"""Load the full embeat table for notebooks.

The table is read lazily from the raw parquet shards, so nothing is copied and
memory is not used until you materialize a subset.

Example:
    from hitradar.data.load import load_embeat

    ds = load_embeat()
    print(ds.count_rows(), ds.schema.names)
    df = ds.to_table(columns=["track_id", "track_name"]).to_pandas()
"""

from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from hitradar.config import load_data_config, repo_path


def load_embeat(data_dir: Path | None = None) -> ds.Dataset:
    """Return the full embeat table as a lazy pyarrow Dataset."""
    if data_dir is None:
        data_dir = repo_path(load_data_config()["embeat"]["raw_dir"])
    shards = sorted(Path(data_dir).glob("data/*.parquet"))
    if not shards:
        raise FileNotFoundError(
            f"No parquet files in {data_dir}. Run: python -m hitradar.data.download"
        )
    return ds.dataset([str(p) for p in shards], format="parquet")


def load_lyrics(columns: list[str] | None = None) -> pa.Table:
    """Genius lyrics for the embeat tracks that matched (one row per track_id).

    Pass columns=["track_id"] to get only the ids of tracks that have lyrics.
    Join to the track table on track_id.
    """
    path = repo_path(load_data_config()["genius"]["output"])
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python -m hitradar.data.lyrics")
    return pq.read_table(path, columns=columns)


def load_midi_matches(columns: list[str] | None = None) -> pa.Table:
    """Best GigaMIDI link per embeat track (see hitradar.data.midi for match levels)."""
    path = repo_path(load_data_config()["gigamidi"]["output"])
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python -m hitradar.data.midi")
    return pq.read_table(path, columns=columns)


def load_msd_matches(columns: list[str] | None = None) -> pa.Table:
    """MIDI via the Million Song Dataset, best link per embeat track (see hitradar.data.msd)."""
    path = repo_path(load_data_config()["msd"]["output"])
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python -m hitradar.data.msd")
    return pq.read_table(path, columns=columns)


def load_midi_track_ids() -> pa.Array:
    """track_ids that have a MIDI link from any source (GigaMIDI or MSD), without duplicates."""
    gigamidi = load_midi_matches(columns=["track_id"])["track_id"].combine_chunks()
    msd = load_msd_matches(columns=["track_id"])["track_id"].combine_chunks()
    return pc.unique(pa.concat_arrays([gigamidi, msd]))
