"""Religious honorific signs and ligatures, expanded to the words people say."""

from __future__ import annotations

import re
from typing import Callable

SALAWAT = {
    "full": "صلی اللہ علیہ وآلہ وسلم",
    "short": "صلی اللہ علیہ وسلم",
}

# Code point -> spoken phrase. "{salawat}" is filled from SALAWAT (configurable,
# because usage differs between communities).
HONORIFICS = {
    "\ufdfa": "{salawat}",           # ﷺ ARABIC LIGATURE SALLALLAHOU ALAYHE WASALLAM
    "\u0610": "{salawat}",           # ؐ  ARABIC SIGN SALLALLAHOU ALAYHE WASSALLAM
    "\u0611": "علیہ السلام",         # ؑ  ARABIC SIGN ALAYHE ASSALLAM
    "\u0612": "رحمۃ اللہ علیہ",      # ؒ  ARABIC SIGN RAHMATULLAH ALAYHE
    "\u0613": "رضی اللہ عنہ",        # ؓ  ARABIC SIGN RADI ALLAHOU ANHU
    "\ufdfb": "جل جلالہ",            # ﷻ ARABIC LIGATURE JALLAJALALOUHOU
    "\ufdf2": "اللہ",                # ﷲ ARABIC LIGATURE ALLAH ISOLATED FORM
}

_HONORIFIC_RE = re.compile("[" + "".join(HONORIFICS) + "]")


def expand_honorifics(
    text: str, salawat: str = "full", record: Callable[[str, str], None] | None = None
) -> str:
    def repl(m: re.Match[str]) -> str:
        phrase = HONORIFICS[m.group(0)].replace("{salawat}", SALAWAT.get(salawat, SALAWAT["full"]))
        if record:
            record(m.group(0), phrase)
        return f" {phrase} "

    return _HONORIFIC_RE.sub(repl, text)
