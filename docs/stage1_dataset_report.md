# Stage 1 Report: Dataset Understanding

*Source: `neyamul-sbr/ArtifactsBengaliCAPTCHA` @ commit `d69a0ddd4d0f2cf5d8297db4d141bc1b5fd76f43`.
All numbers below were produced by `scripts/inspect_dataset.py` (outputs in `outputs/stage1_dataset/`).
Each statement is marked as **[measured]** (computed from the data), **[code]** (read from the original
source code) or **[inferred]** (a reasoned explanation that has not been proven).*

## 1. Access method

- **[measured]** The images are committed to the repository, already extracted, under
  `Attack/Dataset/variation_1..6/`. The multi-part RAR archive in `Attack/` duplicates them (about 98 MB),
  so **extraction is unnecessary** and the archives are never downloaded.
- The dataset is fetched with a git partial clone plus a non-cone sparse checkout of `Attack/Dataset/` and
  `captchaWeb/`, pinned to one commit. It takes about 30 s and about 220 MB on disk (working tree plus git objects).
- Pitfall found and fixed: on Windows Git Bash, sparse patterns with a leading `/` are rewritten into
  `C:/Program Files/Git/...` and silently match nothing. The fetch code calls git without a shell and uses
  patterns without a leading slash.
- Reproducibility check: an independent second download produced a byte-identical `summary.json`.

## 2. Inventory and integrity

| Check | Result |
|---|---|
| Images | **5,980** (V1 998, V2 998, V3 994, V4 996, V5 997, V6 997) **[measured]** |
| Format | all PNG (the original README says `.jpg`) **[measured]** |
| Unreadable or corrupted | **0** (Pillow `verify()` + full decode) **[measured]** |
| Pixel-identical duplicates | **0** **[measured]** |
| Invalid labels (outside alphabet, wrong length, non-NFC) | **0** **[measured]** |

**Why 5,980 and not 6,000?** **[inferred]** The label is the filename, so two images with the same random text
would overwrite each other. Supporting evidence:
- no label occurs twice within any variation, although chance repeats are expected;
- a birthday-collision estimate predicts about 26 lost images from 6 × 1,000 generated, and 20 are missing.

## 3. Labels and alphabet

- **[measured]** 28 characters, exactly the alphabet hard-coded in the generator **[code]**:
  21 letters `অআইএওকখগঘচছজঝপফভমলশসহ` and 7 Bengali digits `১২৪৫৬৭৯` (digits ০, ৩ and ৮ are never used).
- Every character is a single Unicode code point: no conjuncts, vowel signs or hasanta. A character-level
  output layer with 28 classes (+1 CTC blank) represents every label exactly.
- **Length:** 3 characters = 2,518 images, 4 = 2,443, 5 = 1,019 (22,421 characters in total).
  - V1, V4, V6 use lengths 3–5, in roughly equal thirds.
  - V2, V3, V5 use lengths 3–4 only.
- **Class balance:** counts range from 738 (ছ) to 857 (শ); mean 801. A chi-square goodness-of-fit test against
  a uniform distribution gives p = 0.29, so the data are consistent with uniform random sampling. Per-variation
  shares (2.8–4.4%) are within sampling noise. **Class imbalance is not a problem to solve here.**
- Per-position counts are also flat (positions 1–3: 179–254 per character). There is no positional bias to exploit.
- 5,863 unique label strings. 116 strings appear in two variations (1 in three); all of these are different images.

## 4. Image properties per variation

| Var | Size (W×H) | Mode | Lengths | Mean grey | Contrast (std) | Visual description |
|---|---|---|---|---|---|---|
| V1 | 200×80 fixed | RGB | 3–5 | 200.8 | 41.7 | black strokes, crossing lines, grainy background, warped glyphs |
| V2 | 94–144 × 75–79 | RGB | 3–4 | 227.6 | 41.3 | multi-coloured, blurred glyphs on a contour-line texture |
| V3 | 93–148 × 75–79 | RGB | 3–4 | 224.7 | 44.5 | as V2, plus coloured speckle shapes |
| V4 | 200×80 fixed | RGB | 3–5 | 197.2 | 38.9 | multi-coloured glyphs, crossing lines, contour texture |
| V5 | 108–167 × 75–79 | **L (greyscale)** | 3–4 | **124.4** | 25.8 | dark noisy background, crossing lines, overlapping glyphs |
| V6 | 200×80 fixed | RGB | 3–5 | 217.1 | **18.7** | pale low-contrast glyphs on a swirl texture |

V5 is the only greyscale and the only dark variation. V6 has by far the lowest contrast. Both will need attention in
Stage 2 (normalisation and contrast handling).

## 5. Finding: image width leaks the answer length

**[measured]** In V2, V3 and V5, the canvas size is computed from the rendered text width **[code]:
`font.getsize(text)`**. As a result, a single width threshold predicts whether the answer has 3 or 4 characters
with **97.1% (V2), 96.5% (V3) and 96.6% (V5)** accuracy (width–length correlation ≈ 0.88).

This is a design weakness of the CAPTCHA: the image size alone leaks information about the answer. Implications:
- **For the thesis:** report it as a security finding.
- **For modelling:** preprocessing must make this an explicit choice. Aspect-preserving resize with padding keeps
  the cue available; stretching to a fixed size removes it. We will treat this as a controlled variable rather
  than let it act silently.

## 6. Duplicate and near-duplicate analysis

- Perceptual hash (64-bit pHash) distance between random pairs: median 28, minimum 10.
- At a threshold of 6 bits or fewer, 39 pairs were flagged. **On visual inspection every pair has a different label**:
  they share the same crop region of the background texture (`cap1.png`, used by V2/V3/V5 and parts of V4).
- **Conclusion:** there are no duplicate or near-duplicate CAPTCHAs. pHash on this data measures background, not
  content. Leakage control in Stage 3 will therefore group by **label string** (keeping the 116 shared strings in
  one split). We will not group by pHash, which would wrongly merge unrelated CAPTCHAs.
- Shared background crops between train and test are a property of the scheme, not leakage. An attacker
  sees the same backgrounds.

## 7. Generator availability (for the synthetic-data experiment)

**[code]** The generators are available in `captchaWeb/`:
- the **Claptcha family** (`claptcha*.py`, called from `generate_captcha*` in `views.py`): fixed 200×80 canvas, lengths 3–5;
- **`gen_captcha_6/7/8`** in `views.py`: `Bangla.ttf`, `cap1.png` background, lengths 3–4, variable width.

**[inferred]** Likely mapping to the variations, from size, length range and colour mode:

| Generator family | Likely variations | Evidence |
|---|---|---|
| Claptcha (200×80, 3–5 chars) | V1, V4, V6 | fixed 200×80 size and lengths 3–5 match |
| `gen_captcha_6/7/8` (3–4 chars, text-sized) | V2, V3, V5 | variable width, lengths 3–4 match |
| `gen_captcha_8` (`Image.effect_noise` background) | V5 | `effect_noise` produces a greyscale image, and V5 is the only greyscale variation |

**Technical note:** the generators use `ImageFont.getsize()`, which was removed in Pillow 10. They need a small
port (to `getbbox`) before they can run, and the ported output must be checked visually against the real data.

**Font licences** (read from each font's embedded `name` table; 28/28 means full coverage of the alphabet):

| Font file | Family | Coverage | Licence (embedded) | Usable for synthetic data? |
|---|---|---|---|---|
| `Bangla.ttf` | Bangla | 28/28 | GNU GPL | yes |
| `ek_kolom_bold.ttf` | Ekushey Kolom | 28/28 | GNU GPL | yes |
| `Sharifa.ttf` | Ekushey Sharifa | 28/28 | free software (GPL text) | yes |
| `ben.ttf` | BenSenHandwriting | 28/28 | free software (GPL text) | yes |
| `sole.ttf` | SolaimanLipi | 28/28 | SIL OFL 1.0 | yes |
| `mitra.ttf` | Mitra Mono | 28/28 | free to use and distribute | yes |
| `rajon.ttf` | Rajon Shoily | 28/28 | proprietary, "All rights reserved" | **no**; exclude |
| `bd.ttf` | MohanondaMJ | 0/28 (legacy Bijoy encoding) | proprietary | no (also unusable) |
| `Pacifo.ttf` | Pacifico | 0/28 (Latin) | (c) V. Adams | not relevant |

The Claptcha base library is a third-party open-source package. Its licence must be confirmed from its upstream
source before redistributing any ported code. Generating images privately for research is not affected.
The original repository has no licence file, so we cite it and do not redistribute its images or fonts.

## 8. Implications for later stages

1. **Stage 2:** handle the V5 greyscale/dark case and the V6 low-contrast case. Make the resize policy
   (pad vs stretch) an explicit, configurable choice because of the width side channel.
2. **Stage 3:** stratify splits by variation and length. Group by label string (116 shared strings). No image
   needs to be removed: no corrupted files, invalid labels or duplicates were found.
3. **Stage 4:** output layer = 28 characters + CTC blank. Maximum label length = 5.
4. **Metrics:** WER equals 1 − exact-match accuracy (one word per CAPTCHA). Report it, but note the redundancy.
5. **Synthetic experiment (B):** port the generators to Pillow ≥ 10, use licence-cleared fonts only, and validate
   the ported output visually against the real data before training.

## 9. Figures

All figures are in `outputs/stage1_dataset/figures/`:
- `samples_per_variation.png` — 8 random samples per variation, with labels
- `char_frequency.png` — character counts vs the uniform expectation
- `char_share_per_variation.png` — heatmap of character shares
- `length_distribution.png` — label lengths per variation
- `image_sizes.png` — width/height scatter (V1, V4 and V6 overlap at 200×80)
- `intensity.png` — brightness and contrast per variation
- `phash_random_pairs.png` — pHash distance distribution with the threshold
- `closest_pairs.png` — visual check of the flagged near-duplicate pairs
