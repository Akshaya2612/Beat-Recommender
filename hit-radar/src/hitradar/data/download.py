"""Download raw dataset files from Hugging Face into data/raw/.

embeat and GigaMIDI are gated: accept their terms on the dataset pages and log in with
`hf auth login` (or set HF_TOKEN). genius-lyrics is public.

Usage:
    python -m hitradar.data.download            # all sources (embeat, genius, gigamidi)
    python -m hitradar.data.download genius     # one source
"""

import sys

from huggingface_hub import snapshot_download

from hitradar.config import load_data_config, repo_path


def download_source(name: str) -> None:
    cfg = load_data_config()[name]
    local_dir = repo_path(cfg["raw_dir"])
    local_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=cfg["repo_id"],
        repo_type=cfg["repo_type"],
        allow_patterns=cfg["allow_patterns"],
        local_dir=local_dir,
    )
    print(f"Downloaded {name} to {local_dir}")


if __name__ == "__main__":
    names = sys.argv[1:] or ["embeat", "genius", "gigamidi"]
    for n in names:
        download_source(n)
