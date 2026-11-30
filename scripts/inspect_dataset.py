"""Stage 1 - inspect the dataset and write statistics, tables and figures.

Usage (from the project root, after scripts/fetch_data.py):
    python scripts/inspect_dataset.py

Outputs (under <output_root>/stage1_dataset/):
    inventory.csv              one row per image (label checks, size, mode, hashes, ...)
    summary.json               dataset-level and per-variation statistics
    char_frequency.csv         character counts per variation
    position_frequency.csv     character counts per position in the label
    label_duplicates.csv       label strings shared by several images
    exact_duplicates.csv       pixel-identical images
    near_duplicates.csv        image pairs with small perceptual-hash distance
    problems.csv               unreadable images or invalid labels (empty if none)
    figures/*.png              EDA figures
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from bcaptcha.config import load_config, output_root, source_repo_dir
from bcaptcha.data import inspection as insp
from bcaptcha.utils.seed import set_seed
from bcaptcha.viz import eda


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/data.yaml")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    cfg = load_config(args.config)
    icfg, charset = cfg["inspection"], cfg["dataset"]["charset"]
    set_seed(icfg["seed"])
    out_dir = output_root(cfg) / "stage1_dataset"
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    try:
        df = insp.build_inventory(cfg)
    except FileNotFoundError as exc:
        logging.error("%s\nRun scripts/fetch_data.py first.", exc)
        return 1
    # utf-8-sig so Excel shows Bengali correctly; pandas reads it back fine.
    df.to_csv(out_dir / "inventory.csv", index=False, encoding="utf-8-sig")

    problems = df[~df["readable"] | ~df["label_valid"]]
    problems.to_csv(out_dir / "problems.csv", index=False, encoding="utf-8-sig")

    freq = insp.char_frequency_table(df, charset)
    freq.to_csv(out_dir / "char_frequency.csv", encoding="utf-8-sig")
    insp.position_frequency_table(df, charset, cfg["dataset"]["max_length"]).to_csv(
        out_dir / "position_frequency.csv", encoding="utf-8-sig")

    label_dups = insp.label_duplicates(df)
    label_dups.to_csv(out_dir / "label_duplicates.csv", index=False, encoding="utf-8-sig")
    exact = insp.exact_duplicates(df)
    exact.to_csv(out_dir / "exact_duplicates.csv", index=False, encoding="utf-8-sig")
    thr = icfg["near_duplicate_max_distance"]
    near = insp.near_duplicate_pairs(df, thr)
    near.to_csv(out_dir / "near_duplicates.csv", index=False, encoding="utf-8-sig")
    random_d = insp.hamming_distance_sample(df, n_pairs=20000, seed=icfg["seed"])

    summary = insp.summary_statistics(df, charset)
    summary["duplicates"] = {
        "exact_duplicate_images": int(len(exact)),
        "labels_shared_by_multiple_images": int(len(label_dups)),
        "labels_shared_within_one_variation": int(
            df.duplicated(["variation", "label"], keep=False).sum()),
        "near_duplicate_pairs": int(len(near)),
        "near_duplicate_pairs_same_variation": int((near["variation_i"] == near["variation_j"]).sum()) if len(near) else 0,
        "near_duplicate_threshold": thr,
        "random_pair_distance": {"min": int(random_d.min()), "p1": float(_pct(random_d, 1)),
                                 "median": float(_pct(random_d, 50)), "max": int(random_d.max())},
    }
    with (out_dir / "summary.json").open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    font = eda.bengali_font(source_repo_dir(cfg) / icfg["plot_font"])
    if font is None:
        logging.warning("Bengali plot font not found; labels in figures will not render.")
    eda.sample_grid(df, icfg["samples_per_variation"], icfg["seed"], fig_dir / "samples_per_variation.png", font)
    eda.char_frequency_plot(freq, fig_dir / "char_frequency.png", font)
    eda.char_variation_heatmap(freq, fig_dir / "char_share_per_variation.png", font)
    eda.length_distribution_plot(df, fig_dir / "length_distribution.png")
    eda.image_size_plot(df, fig_dir / "image_sizes.png")
    eda.intensity_plot(df, fig_dir / "intensity.png")
    eda.hamming_histogram(random_d, thr, fig_dir / "phash_random_pairs.png")
    eda.pair_gallery(near, df, fig_dir / "closest_pairs.png", font)

    _print_summary(summary)
    print(f"\nAll outputs written to: {out_dir}")
    return 0


def _pct(values, q: float) -> float:
    import numpy as np
    return round(float(np.percentile(values, q)), 1)


def _print_summary(s: dict) -> None:
    print("\n=========== STAGE 1 DATASET SUMMARY ===========")
    print(f"Images: {s['total_images']} (readable {s['readable_images']}, unreadable {s['unreadable_images']})")
    print(f"Invalid labels: {s['invalid_labels']}   non-NFC labels: {s['non_nfc_labels']}")
    print(f"Unique labels: {s['unique_labels']}   total characters: {s['total_characters']}")
    print(f"Vocabulary ({s['vocabulary_size']}): {s['vocabulary_observed']}")
    print(f"Length distribution: {s['length_distribution']}")
    cf = s["char_frequency"]
    print(f"Char frequency: min {cf['min']} ({cf['min_char']}), max {cf['max']} ({cf['max_char']}), "
          f"chi2 uniformity p = {cf['chi2_p_value']}")
    print(f"Duplicates: {s['duplicates']}")
    print(f"\n{'variation':<13}{'images':>7}  {'lengths (len: count)':<28}{'mode':<8}{'width':<10}{'height':<8}")
    for v, d in s["per_variation"].items():
        w, h = d["width"], d["height"]
        lengths = ", ".join(f"{k}:{n}" for k, n in d["length_distribution"].items())
        modes = ",".join(d["modes"])
        print(f"{v:<13}{d['images']:>7}  {lengths:<28}{modes:<8}"
              f"{int(w['min'])}-{int(w['max']):<6}{int(h['min'])}-{int(h['max'])}")


if __name__ == "__main__":
    sys.exit(main())
