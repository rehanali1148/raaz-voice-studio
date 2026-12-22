"""Split a script into short chunks the TTS model can read well.

Works on the original (written) text, so each chunk keeps its display form for the
studio and for subtitles; normalization happens per chunk afterwards.

Script markup understood here:
  [pause 1.5]  [pause 500ms]  [وقفہ 1.5]  <break time="1.5s"/>   explicit pause
  [happy] [خوش] [sad] [اداس] ...                                  emotion from here on
  Name: text                                                      line spoken by saved voice "Name"
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

EMOTIONS = {
    "neutral": "neutral", "عام": "neutral", "نارمل": "neutral",
    "happy": "happy", "خوش": "happy", "خوشی": "happy",
    "sad": "sad", "اداس": "sad", "غمگین": "sad",
    "angry": "angry", "غصہ": "angry", "غصے": "angry",
    "excited": "excited", "پرجوش": "excited",
    "whisper": "whisper", "سرگوشی": "whisper",
    "serious": "serious", "سنجیدہ": "serious",
    "calm": "calm", "پرسکون": "calm",
}

_PAUSE_RE = re.compile(
    r"\[\s*(?:pause|وقفہ)\s*([\d.]+)\s*(ms|s|sec|سیکنڈ)?\s*\]"
    r"|<break\s+time\s*=\s*[\"']?([\d.]+)\s*(ms|s)?[\"']?\s*/?>",
    re.IGNORECASE,
)
_EMOTION_RE = re.compile(r"\[\s*(" + "|".join(map(re.escape, EMOTIONS)) + r")\s*\]", re.IGNORECASE)
_SPEAKER_RE = re.compile(r"^\s*([^:：\n\[\]{}]{1,30}?)\s*[:：]\s+(.+)$")
_SENTENCE_RE = re.compile(r".+?(?:[۔؟!?]+|(?<![A-Z])(?<!\bRs)(?<!\bDr)(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bNo)(?<!\bSt)(?<!\bvs)\.(?!\d)|$)", re.S)
_CLAUSE_CHARS = "،؛;,:"


@dataclass
class Chunk:
    text: str                  # written form (for display and subtitles)
    pause_after_ms: int = 0
    emotion: str | None = None
    speaker: str | None = None  # saved voice name for dialogue lines

    @property
    def words(self) -> int:
        return len(self.text.split())


@dataclass
class ChunkOptions:
    max_words: int = 22
    min_words: int = 3
    clause_pause_ms: int = 150
    sentence_pause_ms: int = 400
    paragraph_pause_ms: int = 800


def _pause_ms(value: str, unit: str | None) -> int:
    seconds = float(value)
    if unit and unit.lower() == "ms":
        return int(seconds)
    return int(seconds * 1000)


def _split_clauses(sentence: str) -> list[str]:
    """Split at commas/semicolons, but not inside numbers (1,500) or times (3:30)."""
    pieces, start = [], 0
    for i, ch in enumerate(sentence):
        if ch in _CLAUSE_CHARS:
            before = sentence[i - 1] if i else ""
            after = sentence[i + 1] if i + 1 < len(sentence) else ""
            if before.isdigit() and after.isdigit():
                continue
            pieces.append(sentence[start : i + 1].strip())
            start = i + 1
    tail = sentence[start:].strip()
    if tail:
        pieces.append(tail)
    return [p for p in pieces if p]


def _split_long(sentence: str, opts: ChunkOptions) -> list[tuple[str, bool]]:
    """Return (text, ends_at_clause) pieces of at most max_words words."""
    if len(sentence.split()) <= opts.max_words:
        return [(sentence, False)]
    out: list[tuple[str, bool]] = []
    current = ""
    for clause in _split_clauses(sentence):
        candidate = f"{current} {clause}".strip()
        if current and len(candidate.split()) > opts.max_words:
            out.append((current, True))
            current = clause
        else:
            current = candidate
    if current:
        out.append((current, False))
    # Clauses that are still too long are cut evenly by words.
    final: list[tuple[str, bool]] = []
    for text, at_clause in out:
        words = text.split()
        if len(words) <= opts.max_words:
            final.append((text, at_clause))
            continue
        n_parts = -(-len(words) // opts.max_words)
        size = -(-len(words) // n_parts)
        for j in range(0, len(words), size):
            last = j + size >= len(words)
            final.append((" ".join(words[j : j + size]), at_clause if last else True))
    if final:
        final[-1] = (final[-1][0], False)
    return final


def _sentences(paragraph: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_RE.findall(paragraph) if s.strip()]


def split_script(text: str, opts: ChunkOptions | None = None, speakers: set[str] | None = None) -> list[Chunk]:
    """Split a whole script into chunks with pauses, emotions and speakers."""
    opts = opts or ChunkOptions()
    speakers_lc = {s.lower(): s for s in (speakers or set())}
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    chunks: list[Chunk] = []
    emotion: str | None = None

    def add(piece: str, pause: int, speaker: str | None) -> None:
        nonlocal emotion
        # Emotion tags switch the emotion from this point on.
        for m in _EMOTION_RE.finditer(piece):
            key = m.group(1)
            emotion = EMOTIONS.get(key.lower(), EMOTIONS.get(key, emotion))
        piece = _EMOTION_RE.sub(" ", piece)
        piece = re.sub(r"\s+", " ", piece).strip()
        if piece:
            chunks.append(Chunk(piece, pause, emotion, speaker))

    paragraphs = re.split(r"\n\s*\n", text)
    for p_index, paragraph in enumerate(paragraphs):
        lines = [ln for ln in paragraph.split("\n") if ln.strip()]
        for line in lines:
            speaker = None
            m = _SPEAKER_RE.match(line)
            if m and m.group(1).strip().lower() in speakers_lc:
                speaker = speakers_lc[m.group(1).strip().lower()]
                line = m.group(2)
            # Explicit pauses split the line into segments.
            segments: list[tuple[str, int | None]] = []
            pos = 0
            for pm in _PAUSE_RE.finditer(line):
                value, unit = (pm.group(1), pm.group(2)) if pm.group(1) else (pm.group(3), pm.group(4))
                segments.append((line[pos : pm.start()], _pause_ms(value, unit)))
                pos = pm.end()
            segments.append((line[pos:], None))
            for seg_text, explicit_pause in segments:
                sentences = _sentences(seg_text)
                for s_index, sentence in enumerate(sentences):
                    for piece, at_clause in _split_long(sentence, opts):
                        add(piece, opts.clause_pause_ms if at_clause else opts.sentence_pause_ms, speaker)
                if explicit_pause is not None:
                    if chunks:
                        chunks[-1] = replace(chunks[-1], pause_after_ms=explicit_pause)
        if chunks and p_index < len(paragraphs) - 1:
            chunks[-1] = replace(chunks[-1], pause_after_ms=max(chunks[-1].pause_after_ms, opts.paragraph_pause_ms))

    chunks = _merge_short(chunks, opts)
    if chunks:
        chunks[-1] = replace(chunks[-1], pause_after_ms=0)
    return chunks


def _merge_short(chunks: list[Chunk], opts: ChunkOptions) -> list[Chunk]:
    """Very short chunks ("جی۔") sound odd alone; join them to the next one when it fits."""
    out: list[Chunk] = []
    i = 0
    while i < len(chunks):
        c = chunks[i]
        while (
            c.words < opts.min_words
            and i + 1 < len(chunks)
            and chunks[i + 1].speaker == c.speaker
            and chunks[i + 1].emotion == c.emotion
            and c.pause_after_ms <= opts.sentence_pause_ms
            and c.words + chunks[i + 1].words <= opts.max_words
        ):
            nxt = chunks[i + 1]
            c = Chunk(f"{c.text} {nxt.text}", nxt.pause_after_ms, c.emotion, c.speaker)
            i += 1
        out.append(c)
        i += 1
    return out
