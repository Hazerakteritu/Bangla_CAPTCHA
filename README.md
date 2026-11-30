# Bengali CAPTCHA Security Evaluation

A deep-learning security evaluation of the Bengali CAPTCHA schemes released with the paper
*"A Usable and Secure Bengali CAPTCHA"*
([original artifacts](https://github.com/neyamul-sbr/ArtifactsBengaliCAPTCHA)).
The original work evaluated the CAPTCHAs against Tesseract OCR only. This project measures
how well trained recognition models (CRNN + CTC and successors) can solve them, and which
generator design choices make them weak.

## Project status

| Stage | Status |
|---|---|
| 1. Setup and dataset understanding | done, awaiting review |
| 2. Preprocessing | not started |
| 3. Dataset preparation (manifest, vocabulary, splits) | not started |
| 4. Baseline model | not started |
| 5. Training pipeline | not started |
| 6. Improvements and controlled experiments | not started |
| 7. Final test evaluation | not started |
| 8. Visualisation | not started |
| 9. Documentation | not started |

## Layout

```
configs/            YAML configuration (data.yaml: source, paths, alphabet, inspection settings)
src/bcaptcha/       importable package
  config.py         config loading, path resolution, env-var overrides
  data/fetch.py     sparse, commit-pinned download of the original dataset
  data/inspection.py  inventory, label checks, statistics, duplicate detection
  viz/eda.py        Stage 1 figures
  utils/seed.py     reproducibility
scripts/            command-line entry points (fetch_data.py, inspect_dataset.py)
notebooks/          thin Colab drivers, one per stage
tests/              unit tests (pytest)
docs/               stage reports
data/, outputs/     generated, git-ignored
```

## Running locally (VS Code)

```powershell
uv venv --python 3.12 .venv                 # or: python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python -m pytest -q                         # 11 passed
python scripts/fetch_data.py                # ~30 s, ~220 MB on disk
python scripts/inspect_dataset.py           # ~30 s, writes outputs/stage1_dataset/
```

In VS Code, select `.venv\Scripts\python.exe` as the interpreter (Ctrl+Shift+P → "Python: Select Interpreter").

## Running on Google Colab

1. Copy this folder to Google Drive as `MyDrive/Captcha`, without `.venv/`, `data/` or `outputs/`.
   Google Drive for Desktop can keep it in sync with VS Code.
2. Open `notebooks/01_stage1_dataset_exploration.ipynb` in Colab and run all cells.
   Raw data goes to the Colab local disk (`/content/data`); results go to Drive (`MyDrive/Captcha/outputs`).

Paths are never hard-coded. Override them with `BCAPTCHA_DATA_ROOT` and `BCAPTCHA_OUTPUT_ROOT`.

## Data source and licensing notes

- The dataset is fetched from the original repository at a pinned commit (`configs/data.yaml`).
  Only `Attack/Dataset/` and `captchaWeb/` are checked out; the RAR archives and Tesseract models are skipped.
- The original repository has **no license file**. Cite the paper and the repository, and do not redistribute the images.
- Font licences vary (GPL, SIL OFL, proprietary). See `docs/stage1_dataset_report.md` §6 before using fonts for synthetic data.
# Bangla_CAPTCHA
