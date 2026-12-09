"""embed/embed_azure.py on a fake container: only pending previews are embedded, in the shared format."""
import io
import os
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_embeds_only_pending_previews(tmp_path, audio):
    blob = tmp_path / "blob"
    (blob / "previews").mkdir(parents=True)
    for t in ["old1", "new1", "new2"]:
        (blob / "previews" / f"{t}.mp3").write_bytes(audio["preview30.mp3"])
    (blob / "embeddings" / "mert").mkdir(parents=True)
    (blob / "embeddings" / "mert" / "part-old-0000.ids").write_text("old1")
    env = {**os.environ, "EMBED_TEST_BLOB_DIR": str(blob), "EMBED_TEST_FAKE_MODEL": "1"}
    out = subprocess.run([sys.executable, str(ROOT / "embed" / "embed_azure.py"), "--part-size", "1"],
                         env=env, capture_output=True, text=True, check=True).stdout
    assert "3 clips available, 1 already embedded, 2 to do in 2 parts" in out
    parts = sorted((blob / "embeddings" / "mert").glob("*-py311-*.parquet"))
    assert len(parts) == 2
    t = pq.read_table(io.BytesIO(parts[0].read_bytes())).to_pydict()
    assert sorted(set(t["slice"])) == [-1, 0, 1, 2] and len(t["vector"][0]) == 768
    again = subprocess.run([sys.executable, str(ROOT / "embed" / "embed_azure.py")], env=env,
                           capture_output=True, text=True, check=True).stdout
    assert "0 to do" in again
