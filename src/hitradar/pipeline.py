"""One-command setup: run the tests, download the raw data, and build the lyrics table.

Run from the activated environment:
    python -m hitradar.pipeline              # tests, downloads, lyrics
    python -m hitradar.pipeline --skip-tests
    python -m hitradar.pipeline --force      # rebuild lyrics even if they exist

Each step is safe to re-run. Downloads check the local copy, and the lyrics
build is skipped when its output already exists unless --force is given.
"""

import argparse
import subprocess
import sys

from hitradar.config import REPO_ROOT, load_data_config, repo_path
from hitradar.data.download import download_source
from hitradar.data.lyrics import build_lyrics
from hitradar.data.midi import build_midi_matches
from hitradar.data.msd import build_msd_matches, download_msd

EMBEAT_HINT = (
    "embeat is gated. Accept its terms at "
    "https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks, "
    "then run `hf auth login` (or set HF_TOKEN) and try again."
)


def run_tests() -> None:
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=REPO_ROOT)
    if result.returncode != 0:
        raise SystemExit("Tests failed. Fix them before downloading data.")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Run tests, download data, build lyrics.")
    parser.add_argument("--skip-tests", action="store_true", help="do not run pytest first")
    parser.add_argument("--force", action="store_true", help="rebuild lyrics even if they exist")
    args = parser.parse_args(argv)

    if not args.skip_tests:
        run_tests()

    for name in ("embeat", "genius", "gigamidi"):
        print(f"== Downloading {name}")
        try:
            download_source(name)
        except Exception as e:
            hint = EMBEAT_HINT if name == "embeat" else ""
            raise SystemExit(f"Download of {name} failed: {e}\n{hint}")

    out = repo_path(load_data_config()["genius"]["output"])
    print("== Building lyrics")
    if out.exists() and not args.force:
        print(f"{out} already exists; skipping (use --force to rebuild).")
    else:
        build_lyrics()

    midi_out = repo_path(load_data_config()["gigamidi"]["output"])
    print("== Linking GigaMIDI MIDI files")
    if midi_out.exists() and not args.force:
        print(f"{midi_out} already exists; skipping (use --force to rebuild).")
    else:
        build_midi_matches()

    print("== Downloading MSD and LMD files (about 2.2 GB)")
    try:
        download_msd()
    except Exception as e:
        raise SystemExit(f"Download of MSD/LMD failed: {e}")

    msd_out = repo_path(load_data_config()["msd"]["output"])
    print("== Linking MSD MIDI files")
    if msd_out.exists() and not args.force:
        print(f"{msd_out} already exists; skipping (use --force to rebuild).")
    else:
        build_msd_matches()

    print("Done. Start Jupyter with `jupyter lab` and open notebooks/.")


if __name__ == "__main__":
    main()
