"""Builds notebooks/embed_py311.ipynb: embed new previews on Colab's free GPU with the catalog's exact versions.

Colab and Kaggle now run Python 3.13, where transformers 4.44.2 (the version the catalog was embedded with)
cannot be installed. The notebook makes a separate Python 3.11 environment with uv and runs
embed/embed_azure.py in it, so new vectors match the old ones. Rebuild after changing encoder.py or
embed_azure.py:

    python tools/build_embed_py311_notebook.py
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
encoder_src = (ROOT / "embed" / "encoder.py").read_text()
job_src = (ROOT / "embed" / "embed_azure.py").read_text()

cells = [
    md("""<a href="https://colab.research.google.com/github/Akshaya2612/Beat-Recommender/blob/feature/hidden-gems/notebooks/embed_py311.ipynb" target="_parent"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> <a href="https://kaggle.com/kernels/welcome?src=https://github.com/Akshaya2612/Beat-Recommender/blob/feature/hidden-gems/notebooks/embed_py311.ipynb" target="_parent"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"/></a>

# Embed new previews on a free GPU (Kaggle or Colab), with the catalog's exact versions

Same job as `embed_modal.py`, without Modal credits. Colab and Kaggle run Python 3.13, where `transformers 4.44.2` (the version
our 273,676 catalog songs were embedded with) can't be installed, so this notebook builds a **separate Python 3.11
environment** (torch 2.4.1, transformers 4.44.2, nnAudio 0.3.3, as in the Modal image) and runs the job there.
New vectors are then comparable with the old ones.

**Before you start.** Kaggle: Session options → Accelerator **GPU T4**, **Internet on**; Add-ons → Secrets → `AZURE_CONN`
attached to this notebook. Colab: Runtime → Change runtime type → **T4 GPU**; Secrets (🔑) → `AZURE_CONN` with notebook access.
It only embeds previews that have no vector yet; if the session stops, run it again and it continues."""),
    md("## 1. A Python 3.11 environment with the pinned versions (about 3–5 minutes)"),
    code('''!pip -q install uv
!uv python install 3.11 -q
!uv venv -q --clear -p 3.11 /tmp/py311
!uv pip install -q --python /tmp/py311/bin/python \\
    "torch==2.4.1" "torchaudio==2.4.1" "transformers==4.44.2" "nnAudio==0.3.3" \\
    "numpy<2" "scipy<1.14" "pyarrow==17.0.0" "huggingface_hub<1.0" azure-storage-blob
!/tmp/py311/bin/python -c "import sys, torch, transformers; print(sys.version.split()[0], 'torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'transformers', transformers.__version__)"'''),
    md("## 2. The job (copies of `embed/encoder.py` and `embed/embed_azure.py`)"),
    code("%%writefile encoder.py\n" + encoder_src),
    code("%%writefile embed_azure.py\n" + job_src),
    md("## 3. Connection string (from Colab Secrets, passed to the job through the environment)"),
    code('''import os
conn = None
try:                                   # Colab Secrets
    from google.colab import userdata
    conn = userdata.get("AZURE_CONN")
except Exception:
    pass
if not conn:
    try:                               # Kaggle: Add-ons -> Secrets, attached to this notebook
        from kaggle_secrets import UserSecretsClient
        conn = UserSecretsClient().get_secret("AZURE_CONN")
    except Exception:
        pass
if not conn:
    from getpass import getpass
    conn = getpass("AZURE_CONN: ")
os.environ["AZURE_CONN"] = conn.strip()
import shutil, subprocess
if shutil.which("ffmpeg") is None:
    subprocess.run("apt-get -qq update && apt-get -qq install -y ffmpeg", shell=True, check=True)
print("ffmpeg:", shutil.which("ffmpeg"))'''),
    md("""## 4. Quick trial: 20 clips

Check the line `mert: N clips available, M already embedded, ... to do`: the "to do" count should be about the number
of new previews (the unpopular songs saved so far). MERT prints a `pos_conv check` line: the difference must be 0."""),
    code("!/tmp/py311/bin/python -u embed_azure.py --limit 20"),
    md("## 5. Everything pending"),
    code("!/tmp/py311/bin/python -u embed_azure.py"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                                "language_info": {"name": "python"}, "accelerator": "GPU"})
out = ROOT / "notebooks" / "embed_py311.ipynb"
nbf.write(nb, out)
print("wrote", out)
