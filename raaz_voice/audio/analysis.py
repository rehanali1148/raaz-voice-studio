"""Frame energy, silence trimming and loudness measurement."""

from __future__ import annotations

import numpy as np

try:  # pyloudnorm gives ITU-R BS.1770 loudness (LUFS)
    import pyloudnorm as _pyln
except ImportError:  # pragma: no cover
    _pyln = None


def frame_db(audio: np.ndarray, sr: int, frame_ms: float = 30.0, hop_ms: float = 10.0) -> np.ndarray:
    """RMS level of each frame in dBFS."""
    frame = max(1, int(sr * frame_ms / 1000))
    hop = max(1, int(sr * hop_ms / 1000))
    if len(audio) < frame:
        audio = np.pad(audio, (0, frame - len(audio)))
    n = 1 + (len(audio) - frame) // hop
    idx = np.arange(frame)[None, :] + hop * np.arange(n)[:, None]
    rms = np.sqrt(np.mean(audio[idx] ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-12)


def active_bounds(audio: np.ndarray, sr: int, threshold_db: float = -40.0, margin_ms: float = 40.0) -> tuple[int, int]:
    """Sample range that contains sound louder than `threshold_db` below the peak frame."""
    if len(audio) == 0:
        return 0, 0
    hop = int(sr * 0.01)
    db = frame_db(audio, sr)
    active = np.where(db > db.max() + threshold_db)[0]
    if len(active) == 0:
        return 0, len(audio)
    margin = int(sr * margin_ms / 1000)
    start = max(0, active[0] * hop - margin)
    end = min(len(audio), active[-1] * hop + int(sr * 0.03) + margin)
    return start, end


def trim_silence(audio: np.ndarray, sr: int, threshold_db: float = -40.0, margin_ms: float = 40.0) -> np.ndarray:
    start, end = active_bounds(audio, sr, threshold_db, margin_ms)
    return audio[start:end]


def loudness_lufs(audio: np.ndarray, sr: int) -> float:
    """Integrated loudness. Falls back to RMS dBFS for very short clips."""
    if _pyln is not None and len(audio) >= int(0.5 * sr):
        value = _pyln.Meter(sr).integrated_loudness(audio.astype(np.float64))
        if np.isfinite(value):
            return float(value)
    rms = np.sqrt(np.mean(audio**2) + 1e-12)
    return float(20 * np.log10(rms + 1e-12)) - 3.0


def normalize_loudness(audio: np.ndarray, sr: int, target_lufs: float) -> np.ndarray:
    current = loudness_lufs(audio, sr)
    if not np.isfinite(current) or current < -70:
        return audio
    return (audio * 10 ** ((target_lufs - current) / 20)).astype(np.float32)
