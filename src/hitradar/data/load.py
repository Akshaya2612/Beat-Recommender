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

import pyarrow.dataset as ds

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
