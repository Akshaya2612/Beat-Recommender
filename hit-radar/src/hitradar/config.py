"""Load project configuration and resolve paths from the repository root."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_CONFIG_PATH = REPO_ROOT / "configs" / "data.yaml"


def load_data_config() -> dict:
    with open(DATA_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def repo_path(relative: str) -> Path:
    return REPO_ROOT / relative
