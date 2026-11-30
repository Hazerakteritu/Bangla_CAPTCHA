"""Configuration loading and path resolution.

Paths in YAML files are relative to the project root, so the same config works
on a Windows laptop and on Google Colab. Two environment variables can redirect
the heavy folders without touching the YAML:

* ``BCAPTCHA_DATA_ROOT``   - raw data location
* ``BCAPTCHA_OUTPUT_ROOT`` - results location (e.g. Google Drive on Colab)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

# src/bcaptcha/config.py -> parents[2] is the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ConfigError(ValueError):
    """Raised when a configuration file is missing or malformed."""


def load_config(path: str | os.PathLike) -> dict[str, Any]:
    """Load a YAML config file. Relative paths are resolved against the project root."""
    config_path = resolve_path(path)
    if not config_path.is_file():
        raise ConfigError(f"Config file not found: {config_path}")
    with config_path.open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise ConfigError(f"Config file is empty or not a mapping: {config_path}")
    return cfg


def resolve_path(path: str | os.PathLike, base: Path = PROJECT_ROOT) -> Path:
    """Expand ``~``/env vars and make ``path`` absolute relative to ``base``."""
    p = Path(os.path.expandvars(os.path.expanduser(str(path))))
    return p if p.is_absolute() else (base / p).resolve()


def data_root(cfg: dict[str, Any]) -> Path:
    """Directory that contains the downloaded source repository."""
    override = os.environ.get("BCAPTCHA_DATA_ROOT")
    return resolve_path(override) if override else resolve_path(cfg["paths"]["data_root"])


def output_root(cfg: dict[str, Any]) -> Path:
    """Directory where all generated results are written."""
    override = os.environ.get("BCAPTCHA_OUTPUT_ROOT")
    return resolve_path(override) if override else resolve_path(cfg["paths"]["output_root"])


def source_repo_dir(cfg: dict[str, Any]) -> Path:
    """Local folder of the sparse-cloned original repository."""
    return data_root(cfg) / cfg["source"]["local_dirname"]


def dataset_dir(cfg: dict[str, Any]) -> Path:
    """Folder that holds the ``variation_*`` image directories."""
    return source_repo_dir(cfg) / cfg["dataset"]["images_subdir"]
