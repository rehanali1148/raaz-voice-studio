"""Urdu text front-end: turns written Urdu into text a TTS model can read aloud.

    >>> normalize("آج 22/12/2026 ہے اور قیمت Rs. 1,500 ہے").text
    'آج بائیس دسمبر دو ہزار چھبیس ہے اور قیمت پندرہ سو روپے ہے'
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping

from .english import convert_english
from .honorifics import expand_honorifics
from .lexicon import apply_lexicon, apply_respellings
from .numbers import expand_numbers
from .unicode_map import clean_unicode, collapse_spaces

__all__ = ["NormalizeOptions", "NormalizeResult", "normalize", "SUPPORTED_LANGUAGES"]

# Full front-end for Urdu. Other languages only get Unicode/whitespace clean-up for now.
SUPPORTED_LANGUAGES = {"ur"}

# Inline tags such as [laughter] or [sigh] are passed to the model untouched.
_TAG_RE = re.compile(r"\[[^\[\]\n]{1,40}\]")
_PLACEHOLDER_BASE = 0xE100  # private-use code points, untouched by every rule


@dataclass
class NormalizeOptions:
    lang: str = "ur"
    english_mode: str = "urdu_script"  # "urdu_script" or "keep"
    number_style: str = "colloquial"   # "colloquial" (1500 -> پندرہ سو) or "standard"
    salawat: str = "full"              # "full" or "short"
    strip_diacritics: bool = False     # keep user-typed aerab by default
    expand_numbers: bool = True
    expand_honorifics: bool = True


@dataclass
class NormalizeResult:
    text: str
    changes: list[tuple[str, str]] = field(default_factory=list)
    unknown_english: list[str] = field(default_factory=list)


def normalize(
    text: str,
    options: NormalizeOptions | None = None,
    lexicon: Mapping[str, str] | None = None,
) -> NormalizeResult:
    """Normalize one piece of text and report every change that was made."""
    opts = options or NormalizeOptions()
    changes: list[tuple[str, str]] = []
    unknown: list[str] = []

    def record(original: str, replacement: str) -> None:
        changes.append((original.strip(), replacement.strip()))

    tags: list[str] = []

    def protect(m: re.Match[str]) -> str:
        tags.append(m.group(0))
        return f" {chr(_PLACEHOLDER_BASE + len(tags) - 1)} "

    text = _TAG_RE.sub(protect, text)

    if opts.lang in SUPPORTED_LANGUAGES:
        if opts.expand_honorifics:
            text = expand_honorifics(text, opts.salawat, record)
        text = clean_unicode(text, strip_diacritics=opts.strip_diacritics)
        text = apply_respellings(text, record)
        if lexicon:
            cleaned = {clean_unicode(k): clean_unicode(v) for k, v in lexicon.items()}
            text = apply_lexicon(text, cleaned, record)
        if opts.expand_numbers:
            text = expand_numbers(text, opts.number_style, record)
        if opts.english_mode == "urdu_script":
            text = convert_english(text, record, unknown)
    else:
        text = clean_unicode(text)
        text = apply_respellings(text, record)
        if lexicon:
            text = apply_lexicon(text, lexicon, record)

    text = collapse_spaces(text)
    for i, tag in enumerate(tags):
        text = text.replace(chr(_PLACEHOLDER_BASE + i), tag)
    return NormalizeResult(text=text, changes=changes, unknown_english=unknown)
