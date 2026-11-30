"""Stage 1 - download the original dataset (sparse, pinned commit) and verify it.

Usage (from the project root):
    python scripts/fetch_data.py                      # uses configs/data.yaml
    python scripts/fetch_data.py --force              # delete and re-download
    BCAPTCHA_DATA_ROOT=/content/data python scripts/fetch_data.py   # Colab: fast local disk
"""

from __future__ import annotations

import argparse
import logging
import sys

from bcaptcha.config import load_config, source_repo_dir
from bcaptcha.data.fetch import FetchError, fetch_dataset, verify_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/data.yaml")
    parser.add_argument("--force", action="store_true", help="re-download even if present")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    cfg = load_config(args.config)
    try:
        fetch_dataset(cfg, force=args.force)
        counts = verify_dataset(cfg)
    except FetchError as exc:
        logging.error("%s", exc)
        return 1

    print(f"\nDataset location: {source_repo_dir(cfg)}")
    for variation, n in counts.items():
        print(f"  {variation}: {n} images")
    print(f"  total: {sum(counts.values())} images")
    return 0


if __name__ == "__main__":
    sys.exit(main())
