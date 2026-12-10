import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from hitradar.data.load import load_embeat


def test_load_embeat_reads_all_shards(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    for i in range(2):
        pq.write_table(pa.table({"track_id": [f"t{i}a", f"t{i}b"]}), data / f"train-{i}.parquet")
    ds = load_embeat(tmp_path)
    assert ds.count_rows() == 4


def test_load_embeat_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="download"):
        load_embeat(tmp_path)
