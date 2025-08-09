"""
Sorani (Central Kurdish) text normalizer utilities.

normalize_ckb(text) performs common pre-tokenization cleanup:
- Normalize Arabic letters to Kurdish forms: ي→ی (U+06CC), ك→ک (U+06A9)
- Normalize Arabic/Persian digits to ASCII 0-9
- Remove tatweel (ـ) and Arabic diacritics (harakat)
- Collapse multiple spaces and trim
"""

from __future__ import annotations

import re
from typing import Final


_ARABIC_DIACRITICS_PATTERN: Final[re.Pattern] = re.compile(
    "[\u064B-\u065F\u0670\u06D6-\u06ED]"
)

_TATWEEL_PATTERN: Final[re.Pattern] = re.compile("\u0640")

_WHITESPACE_PATTERN: Final[re.Pattern] = re.compile(r"\s+")

_DIGITS_MAP: Final[dict[int, str]] = {
    # Arabic-Indic digits ٠١٢٣٤٥٦٧٨٩
    ord("٠"): "0",
    ord("١"): "1",
    ord("٢"): "2",
    ord("٣"): "3",
    ord("٤"): "4",
    ord("٥"): "5",
    ord("٦"): "6",
    ord("٧"): "7",
    ord("٨"): "8",
    ord("٩"): "9",
    # Eastern Arabic (Persian) digits ۰۱۲۳۴۵۶۷۸۹
    ord("۰"): "0",
    ord("۱"): "1",
    ord("۲"): "2",
    ord("۳"): "3",
    ord("۴"): "4",
    ord("۵"): "5",
    ord("۶"): "6",
    ord("۷"): "7",
    ord("۸"): "8",
    ord("۹"): "9",
}


def normalize_ckb(text: str) -> str:
    """
    Normalize Sorani (ckb) text into a canonical form suitable for tokenization.

    Steps:
    - Map Arabic variants to Kurdish: ك→ک, ي→ی
    - Normalize Arabic/Persian digits to ASCII
    - Remove tatweel and diacritics
    - Collapse whitespace and trim

    Example:
        >>> normalize_ckb("كوردستان ٢٠٢٥ ـ ي")
        'کوردستان 2025 ی'
    """
    if not text:
        return ""

    # 1) Letter normalization
    # Arabic Kaf (U+0643) to Kurdish Keheh (U+06A9)
    # Arabic Yeh (U+064A) to Kurdish Yeh (U+06CC)
    text = text.replace("ك", "ک").replace("ي", "ی")

    # 2) Digit normalization
    text = text.translate(_DIGITS_MAP)

    # 3) Remove tatweel and diacritics
    text = _TATWEEL_PATTERN.sub("", text)
    text = _ARABIC_DIACRITICS_PATTERN.sub("", text)

    # 4) Collapse whitespace and trim
    text = _WHITESPACE_PATTERN.sub(" ", text).strip()

    return text


__all__ = ["normalize_ckb"]


