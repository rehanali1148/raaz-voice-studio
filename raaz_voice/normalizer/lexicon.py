"""User pronunciation dictionary and inline respellings."""

from __future__ import annotations

import re
from typing import Callable, Mapping

# {word|respelling}: say `respelling` here, show `word` everywhere else.
RESPELL_RE = re.compile(r"\{([^{}|]+)\|([^{}]+)\}")


def apply_respellings(text: str, record: Callable[[str, str], None] | None = None) -> str:
    def repl(m: re.Match[str]) -> str:
        if record:
            record(m.group(1), m.group(2).strip())
        return m.group(2).strip()

    return RESPELL_RE.sub(repl, text)


def strip_respellings(text: str) -> str:
    """The display form: keep the written word, drop the respelling."""
    return RESPELL_RE.sub(lambda m: m.group(1), text)


def apply_lexicon(
    text: str, lexicon: Mapping[str, str] | None, record: Callable[[str, str], None] | None = None
) -> str:
    """Replace whole words from the user's dictionary. Latin keys match case-insensitively."""
    if not lexicon:
        return text
    entries = {k.strip(): v.strip() for k, v in lexicon.items() if k and k.strip() and v and v.strip()}
    if not entries:
        return text
    keys = sorted(entries, key=len, reverse=True)
    lowered = {k.lower(): v for k, v in entries.items()}
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(k) for k in keys) + r")(?!\w)", re.IGNORECASE)

    def repl(m: re.Match[str]) -> str:
        word = m.group(0)
        out = entries.get(word) or lowered.get(word.lower(), word)
        if record and out != word:
            record(word, out)
        return out

    return pattern.sub(repl, text)
