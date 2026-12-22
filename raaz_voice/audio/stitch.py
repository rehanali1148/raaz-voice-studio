"""Join generated sentences with natural pauses."""

from __future__ import annotations

import numpy as np

from .analysis import frame_db, trim_silence


def _active_rms_db(audio: np.ndarray, sr: int) -> float:
    db = frame_db(audio, sr)
    loud = db[db > db.max() - 30]
    return float(np.mean(loud)) if len(loud) else float(db.max())


def stitch(
    segments: list[np.ndarray],
    pauses_ms: list[int],
    sr: int,
    match_loudness: bool = True,
    room_tone: bool = True,
    fade_ms: float = 8.0,
    seed: int = 0,
) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """Concatenate segments with exact pauses; return audio and (start, end) seconds per segment."""
    rng = np.random.default_rng(seed)
    trimmed = [trim_silence(np.asarray(s, dtype=np.float32), sr, threshold_db=-45, margin_ms=30) for s in segments]
    if match_loudness and trimmed:
        levels = [_active_rms_db(s, sr) for s in trimmed if len(s)]
        target = float(np.median(levels)) if levels else 0.0
        out_segments = []
        for s in trimmed:
            if len(s):
                gain_db = float(np.clip(target - _active_rms_db(s, sr), -6.0, 6.0))
                s = s * 10 ** (gain_db / 20)
            out_segments.append(s.astype(np.float32))
        trimmed = out_segments

    fade = int(sr * fade_ms / 1000)
    pieces: list[np.ndarray] = []
    timings: list[tuple[float, float]] = []
    cursor = 0
    for i, seg in enumerate(trimmed):
        seg = seg.copy()
        if fade and len(seg) > 2 * fade:
            ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
            seg[:fade] *= ramp
            seg[-fade:] *= ramp[::-1]
        pieces.append(seg)
        timings.append((cursor / sr, (cursor + len(seg)) / sr))
        cursor += len(seg)
        pause = pauses_ms[i] if i < len(pauses_ms) else 0
        n = int(sr * max(0, pause) / 1000)
        if n:
            # Very quiet room tone sounds more natural than digital silence.
            gap = (rng.standard_normal(n).astype(np.float32) * 10 ** (-72 / 20)) if room_tone else np.zeros(n, np.float32)
            pieces.append(gap)
            cursor += n
    audio = np.concatenate(pieces) if pieces else np.zeros(0, np.float32)
    return audio, timings
