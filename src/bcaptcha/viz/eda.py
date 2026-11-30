"""Exploratory-data-analysis figures for Stage 1.

Every function takes data, writes one PNG and returns its path, so the same
code serves the command-line script and the Colab notebook.

Bengali labels are drawn with a font file passed in explicitly (the OFL-licensed
SolaimanLipi shipped with the source repository), because Matplotlib's default
fonts have no Bengali glyphs. Our alphabet has no conjuncts or vowel signs, so
Matplotlib's lack of complex-script shaping does not affect rendering.
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")  # headless: works in scripts and on Colab
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.font_manager import FontProperties
from PIL import Image

from bcaptcha.config import PROJECT_ROOT

DPI = 150


def bengali_font(font_path: Path | None) -> FontProperties | None:
    """FontProperties for Bengali text, or None (plots still work, labels show boxes)."""
    if font_path is not None and Path(font_path).is_file():
        return FontProperties(fname=str(font_path))
    return None


def _save(fig: plt.Figure, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return out


def _abs(relpath: str) -> Path:
    p = Path(relpath)
    return p if p.is_absolute() else PROJECT_ROOT / p


def sample_grid(df: pd.DataFrame, n_per_variation: int, seed: int, out: Path,
                font: FontProperties | None) -> Path:
    """Random samples from every variation, shown at native resolution, with labels."""
    variations = sorted(df["variation"].unique())
    fig, axes = plt.subplots(len(variations), n_per_variation,
                             figsize=(2.2 * n_per_variation, 1.25 * len(variations)), squeeze=False,
                             layout="constrained")
    for r, var in enumerate(variations):
        sub = df[(df["variation"] == var) & df["readable"]]
        picks = sub.sample(n=min(n_per_variation, len(sub)), random_state=seed)
        for c in range(n_per_variation):
            ax = axes[r, c]
            ax.set_xticks([]), ax.set_yticks([])
            if c >= len(picks):
                ax.axis("off")
                continue
            row = picks.iloc[c]
            with Image.open(_abs(row["relpath"])) as im:
                ax.imshow(np.asarray(im.convert("RGB")))
            ax.set_title(row["label"], fontproperties=font, fontsize=10)
            if c == 0:
                ax.set_ylabel(var.replace("variation_", "V"), fontsize=10)
    fig.suptitle("Random samples per variation (title = ground-truth label)")
    return _save(fig, out)


def char_frequency_plot(freq: pd.DataFrame, out: Path, font: FontProperties | None) -> Path:
    """Bar chart of total character counts with the uniform-expectation line."""
    total = freq["all"]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.bar(range(len(total)), total.to_numpy(), color="#4C72B0")
    ax.axhline(total.mean(), color="#C44E52", ls="--", lw=1, label=f"uniform expectation ({total.mean():.0f})")
    ax.set_xticks(range(len(total)))
    ax.set_xticklabels(total.index, fontproperties=font, fontsize=12)
    ax.set_ylabel("occurrences")
    ax.set_title("Character frequency across the whole dataset")
    ax.legend(loc="lower right")
    return _save(fig, out)


def char_variation_heatmap(freq: pd.DataFrame, out: Path, font: FontProperties | None) -> Path:
    """Share of each character within each variation (columns sum to 100%)."""
    per_var = freq.drop(columns="all")
    share = per_var / per_var.sum(axis=0) * 100
    fig, ax = plt.subplots(figsize=(11, 3.2))
    im = ax.imshow(share.T.to_numpy(), aspect="auto", cmap="viridis")
    ax.set_xticks(range(len(share.index)))
    ax.set_xticklabels(share.index, fontproperties=font, fontsize=12)
    ax.set_yticks(range(len(share.columns)))
    ax.set_yticklabels([c.replace("variation_", "V") for c in share.columns])
    fig.colorbar(im, ax=ax, label="% of characters in variation")
    ax.set_title("Character share per variation (uniform = 3.57%)")
    return _save(fig, out)


def length_distribution_plot(df: pd.DataFrame, out: Path) -> Path:
    """Grouped bars: number of images of each label length, per variation."""
    table = df.groupby(["variation", "length"]).size().unstack(fill_value=0)
    fig, ax = plt.subplots(figsize=(8, 3.6))
    table.index = [v.replace("variation_", "V") for v in table.index]
    table.plot(kind="bar", ax=ax, rot=0, width=0.8)
    ax.set_xlabel("variation")
    ax.set_ylabel("images")
    ax.legend(title="label length")
    ax.set_title("CAPTCHA length distribution")
    return _save(fig, out)


def image_size_plot(df: pd.DataFrame, out: Path) -> Path:
    """Width vs height scatter, coloured by variation (jittered to show overlap)."""
    r = df[df["readable"]]
    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(7, 4))
    for var, g in r.groupby("variation"):
        jitter = rng.uniform(-0.4, 0.4, size=(2, len(g)))
        ax.scatter(g["width"] + jitter[0], g["height"] + jitter[1], s=6, alpha=0.5,
                   label=var.replace("variation_", "V"))
    ax.set_xlabel("width (px)")
    ax.set_ylabel("height (px)")
    ax.set_title("Image dimensions")
    ax.legend(markerscale=3)
    return _save(fig, out)


def intensity_plot(df: pd.DataFrame, out: Path) -> Path:
    """Box plots of per-image mean brightness and contrast (std) by variation."""
    r = df[df["readable"]]
    variations = sorted(r["variation"].unique())
    labels = [v.replace("variation_", "V") for v in variations]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, col, title in ((axes[0], "mean_intensity", "Mean grey level"),
                           (axes[1], "std_intensity", "Contrast (grey-level std)")):
        ax.boxplot([r.loc[r["variation"] == v, col] for v in variations], tick_labels=labels)
        ax.set_title(title)
    return _save(fig, out)


def hamming_histogram(random_distances: Sequence[int], threshold: int, out: Path) -> Path:
    """Distribution of pHash distances between random pairs, with the duplicate threshold."""
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.hist(random_distances, bins=range(0, 66), color="#4C72B0")
    ax.axvline(threshold + 0.5, color="#C44E52", ls="--", label=f"near-duplicate threshold (<= {threshold})")
    ax.set_xlabel("pHash Hamming distance (bits of 64)")
    ax.set_ylabel("random pairs")
    ax.set_title("How different are two random CAPTCHAs?")
    ax.legend()
    return _save(fig, out)


def pair_gallery(pairs: pd.DataFrame, df: pd.DataFrame, out: Path,
                 font: FontProperties | None, max_pairs: int = 12) -> Path | None:
    """Side-by-side view of the closest pairs, to judge near-duplicates by eye."""
    if pairs.empty:
        return None
    lookup = df.set_index(["variation", "filename"])["relpath"]
    shown = pairs.head(max_pairs)
    fig, axes = plt.subplots(len(shown), 2, figsize=(5, 1.3 * len(shown)), squeeze=False,
                             layout="constrained")
    for k, (_, p) in enumerate(shown.iterrows()):
        for s, side in enumerate(("i", "j")):
            ax = axes[k, s]
            with Image.open(_abs(lookup[(p[f"variation_{side}"], p[f"filename_{side}"])])) as im:
                ax.imshow(np.asarray(im.convert("RGB")))
            ax.set_xticks([]), ax.set_yticks([])
            ax.set_title(f"{p[f'variation_{side}'].replace('variation_', 'V')}  {p[f'label_{side}']}  d={p['distance']}",
                         fontproperties=font, fontsize=8)
    fig.suptitle("Closest pHash pairs")
    return _save(fig, out)
