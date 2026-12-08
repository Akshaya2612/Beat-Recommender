"""Creates (or updates) a PRIVATE Hugging Face Space from demo_santi/ plus the model files the stage-4 notebook wrote to out/.

Needs a token that can WRITE to your account:  hf auth login   (a read-only token fails with 403).

    python tools/deploy_stage4_space.py                      # -> <you>/beat-recommender-stage4, private
    python tools/deploy_stage4_space.py --space you/other-name

The model files go inside the Space repo (assets/), and the Space variable LOCAL_ASSETS=assets tells the app to read them
there, so no second repo and no read token are needed. Optional secret (add it in the Space settings):
AUDD_API_TOKEN.
"""
import argparse
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILES = ["head.pt", "index.faiss", "catalog.parquet", "style.npy", "style_center.npy", "blend.json", "bpm.parquet"]

ap = argparse.ArgumentParser()
ap.add_argument("--space", help="owner/name; default <you>/beat-recommender-stage4")
ap.add_argument("--out", default=str(ROOT / "out"), help="folder with the notebook's model files")
args = ap.parse_args()

out = Path(args.out)
missing = [f for f in MODEL_FILES[:5] if not (out / f).exists()]
assert not missing, f"{out} is missing {missing}: run the stage-4 notebook first"

api = HfApi()
space = args.space or f"{api.whoami()['name']}/beat-recommender-stage4"
api.create_repo(space, repo_type="space", space_sdk="gradio", private=True, exist_ok=True)
api.upload_folder(folder_path=str(ROOT / "demo_santi"), repo_id=space, repo_type="space", ignore_patterns=["__pycache__/*"])
api.upload_folder(folder_path=str(out), repo_id=space, repo_type="space", path_in_repo="assets", allow_patterns=MODEL_FILES)
api.add_space_variable(space, "LOCAL_ASSETS", "assets")
print("private Space:", f"https://huggingface.co/spaces/{space}", "| it builds for a few minutes; watch the Logs tab")
