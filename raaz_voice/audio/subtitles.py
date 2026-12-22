"""SRT subtitles from segment timings."""

from __future__ import annotations

import re

_TAG_RE = re.compile(r"\[[^\[\]]*\]|<break[^<>]*>|\{([^{}|]+)\|[^{}]+\}")


def strip_markup(text: str) -> str:
    """Drop [tags] and <break/> marks, and keep the written form of {word|respelling}."""
    return re.sub(r"\s+", " ", _TAG_RE.sub(lambda m: m.group(1) or "", text)).strip()


def _ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_srt(entries: list[tuple[float, float, str]]) -> str:
    blocks = []
    for i, (start, end, text) in enumerate(entries, 1):
        blocks.append(f"{i}\n{_ts(start)} --> {_ts(end)}\n{strip_markup(text)}\n")
    return "\n".join(blocks)
