"""Unicode clean-up for Urdu text.

Rules here are Urdu-specific. Other languages that share the Perso-Arabic script
(Sindhi, Saraiki, Shahmukhi Punjabi) need their own tables: for example Sindhi's
standard k is U+06AA (ڪ) and must not be rewritten.
"""

from __future__ import annotations

import re
import unicodedata

# Characters that are commonly typed with Arabic code points, mapped to the Urdu ones.
URDU_CHAR_MAP = {
    "\u0643": "\u06a9",  # ARABIC LETTER KAF -> KEHEH (ک)
    "\u064a": "\u06cc",  # ARABIC LETTER YEH -> FARSI YEH (ی)
    "\u0649": "\u06cc",  # ALEF MAKSURA -> FARSI YEH (ی)
    "\u0647": "\u06c1",  # ARABIC LETTER HEH -> HEH GOAL (ہ)
    "\u06d5": "\u06c1",  # AE -> HEH GOAL (ہ)
    "\u0629": "\u06c3",  # TEH MARBUTA -> TEH MARBUTA GOAL (ۃ)
    "\u066a": "%",       # ARABIC PERCENT SIGN
    "\u066b": ".",       # ARABIC DECIMAL SEPARATOR
    "\u066c": ",",       # ARABIC THOUSANDS SEPARATOR
}

# Invisible or layout-only characters.
INVISIBLE_MAP = {
    "\u0640": "",   # TATWEEL (kashida)
    "\u200b": " ",  # ZERO WIDTH SPACE marks a word boundary
    "\u200c": "",   # ZERO WIDTH NON-JOINER
    "\u200d": "",   # ZERO WIDTH JOINER
    "\u200e": "",   # LEFT-TO-RIGHT MARK
    "\u200f": "",   # RIGHT-TO-LEFT MARK
    "\u202a": "", "\u202b": "", "\u202c": "", "\u202d": "", "\u202e": "",
    "\u2066": "", "\u2067": "", "\u2068": "", "\u2069": "",
    "\ufeff": "",   # BYTE ORDER MARK
    "\u00a0": " ",  # NO-BREAK SPACE
    "\u3000": " ",
}

# Arabic-Indic (U+0660..) and Extended Arabic-Indic / Urdu (U+06F0..) digits.
DIGIT_MAP = {chr(0x0660 + i): str(i) for i in range(10)}
DIGIT_MAP.update({chr(0x06F0 + i): str(i) for i in range(10)})

# Harakat (zabar, zer, pesh, tanween, shadda, sukun) and superscript alef.
DIACRITICS_RE = re.compile("[\u064b-\u0652\u0670]")

_PRESENTATION_FORMS_RE = re.compile("[\ufb50-\ufdff\ufe70-\ufeff]")

_TRANSLATE = str.maketrans({**URDU_CHAR_MAP, **INVISIBLE_MAP, **DIGIT_MAP})


def _decompose_presentation_forms(text: str) -> str:
    # Old fonts and PDFs produce Arabic presentation forms; NFKC maps them to base
    # letters. Honorific ligatures (U+FDF2, U+FDFA, U+FDFB) must be expanded before this.
    return _PRESENTATION_FORMS_RE.sub(lambda m: unicodedata.normalize("NFKC", m.group(0)), text)


def clean_unicode(text: str, strip_diacritics: bool = False) -> str:
    """Return Urdu text with consistent code points, digits and whitespace."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _decompose_presentation_forms(text)
    text = text.translate(_TRANSLATE)
    text = unicodedata.normalize("NFC", text)
    if strip_diacritics:
        text = DIACRITICS_RE.sub("", text)
    return text


def collapse_spaces(text: str) -> str:
    """Collapse runs of spaces/tabs but keep line breaks (they mark paragraphs)."""
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    # No space before Urdu/Latin punctuation.
    text = re.sub(r" +([۔،؟!?,.;؛:])", r"\1", text)
    return text.strip()
