"""Unit tests for Stage 1 inspection helpers (no dataset download needed)."""

import unicodedata

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from bcaptcha.data import inspection as insp

CHARSET = "অআইএওকখগঘচছজঝপফভমলশসহ১২৪৫৬৭৯"


def test_charset_is_28_single_codepoints():
    assert len(CHARSET) == 28 == len(set(CHARSET))
    assert all(unicodedata.normalize("NFC", c) == c for c in CHARSET)


@pytest.mark.parametrize("label, valid", [
    ("অঅগছ", True),
    ("১২৪", True),
    ("অআ", False),          # too short
    ("অআইএওক", False),      # too long
    ("অa৪", False),         # Latin letter
    ("কি৪", False),         # vowel sign ি is not in the alphabet
    ("৩৪৫", False),         # digit ৩ is not used by the generator
])
def test_validate_label(label, valid):
    assert insp.validate_label(label, CHARSET, 3, 5)["label_valid"] is valid


def test_validate_label_detects_non_nfc():
    # ো (U+09CB) = ে (U+09C7) + া (U+09BE); NFC composes the pair, so the
    # two-codepoint spelling is not NFC. (য় U+09DF would NOT work as an example:
    # it is a composition exclusion, so its NFC form is the decomposed one.)
    decomposed = "ককো"
    assert unicodedata.normalize("NFC", decomposed) == "ককো"
    assert insp.validate_label(decomposed, CHARSET, 3, 5)["is_nfc"] is False


def test_hamming_and_near_duplicates():
    hashes = ["0000000000000000", "0000000000000003", "ffffffffffffffff"]
    df = pd.DataFrame({"readable": True, "phash": hashes, "variation": "v",
                       "filename": ["a", "b", "c"], "label": ["a", "b", "c"]})
    pairs = insp.near_duplicate_pairs(df, max_distance=2)
    assert len(pairs) == 1 and pairs.loc[0, "distance"] == 2
    assert set(pairs.loc[0, ["filename_i", "filename_j"]]) == {"a", "b"}
    assert insp.near_duplicate_pairs(df, max_distance=64).shape[0] == 3


def test_inspect_image_flags_corrupt_file(tmp_path):
    good = tmp_path / "ককক.png"
    Image.fromarray(np.zeros((10, 20, 3), dtype=np.uint8)).save(good)
    bad = tmp_path / "খখখ.png"
    bad.write_bytes(good.read_bytes()[:40])  # truncated PNG
    assert insp.inspect_image(good)["readable"] is True
    rec = insp.inspect_image(bad)
    assert rec["readable"] is False and rec["error"]
