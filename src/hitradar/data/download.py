"""Download raw dataset files from Hugging Face into data/raw/.

Requires a Hugging Face token (env var HF_TOKEN, or `hf auth login`) and
accepting the dataset terms on its page, because the dataset is gated.
"""

from huggingface_hub import snapshot_download

from hitradar.config import load_data_config, repo_path


def download_embeat() -> None:
    cfg = load_data_config()["embeat"]
    local_dir = repo_path(cfg["raw_dir"])
    local_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=cfg["repo_id"],
        repo_type=cfg["repo_type"],
        allow_patterns=cfg["allow_patterns"],
        local_dir=local_dir,
    )
    print(f"Downloaded to {local_dir}")


if __name__ == "__main__":
    download_embeat()
