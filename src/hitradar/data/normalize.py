"""Normalize titles and artist names so they can be matched across datasets."""

import re
import unicodedata

_BRACKETS = re.compile(r"\([^)]*\)|\[[^\]]*\]")
_FEAT = re.compile(r"\b(feat\.?|ft\.?|featuring)\b.*$")
_NON_ALNUM = re.compile(r"[^a-z0-9 ]+")


def normalize_text(text: str | None) -> str:
    """Lowercase, strip accents, drop bracketed text and 'feat.' credits, keep letters and digits."""
    if not isinstance(text, str) or not text:
        return ""
    s = unicodedata.normalize("NFKD", text)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = _BRACKETS.sub(" ", s)
    s = _FEAT.sub(" ", s)
    s = _NON_ALNUM.sub(" ", s)
    return " ".join(s.split())
