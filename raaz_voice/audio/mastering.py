"""Output mastering: gentle EQ, compression, loudness target and a peak limiter."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, lfilter, sosfilt

from .analysis import loudness_lufs, normalize_loudness


@dataclass(frozen=True)
class Preset:
    label: str
    target_lufs: float | None
    ceiling_db: float
    eq: bool
    compress: bool


PRESETS = {
    "raw": Preset("Raw studio (no processing)", None, -1.0, False, False),
    "youtube": Preset("YouTube voiceover (-14 LUFS)", -14.0, -1.5, True, True),
    "podcast": Preset("Podcast / storytelling (-16 LUFS)", -16.0, -1.5, True, True),
    "audiobook": Preset("Audiobook (-19 LUFS, -3 dB peak)", -19.0, -3.0, True, True),
}


def _biquad_shelf(sr: int, freq: float, gain_db: float, kind: str) -> tuple[np.ndarray, np.ndarray]:
    """RBJ cookbook shelving filter (slope 1)."""
    a = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * freq / sr
    cos_w0, sin_w0 = np.cos(w0), np.sin(w0)
    alpha = sin_w0 / 2 * np.sqrt(2)
    sq = 2 * np.sqrt(a) * alpha
    if kind == "low":
        b = [a * ((a + 1) - (a - 1) * cos_w0 + sq), 2 * a * ((a - 1) - (a + 1) * cos_w0), a * ((a + 1) - (a - 1) * cos_w0 - sq)]
        den = [(a + 1) + (a - 1) * cos_w0 + sq, -2 * ((a - 1) + (a + 1) * cos_w0), (a + 1) + (a - 1) * cos_w0 - sq]
    else:
        b = [a * ((a + 1) + (a - 1) * cos_w0 + sq), -2 * a * ((a - 1) + (a + 1) * cos_w0), a * ((a + 1) + (a - 1) * cos_w0 - sq)]
        den = [(a + 1) - (a - 1) * cos_w0 + sq, 2 * ((a - 1) - (a + 1) * cos_w0), (a + 1) - (a - 1) * cos_w0 - sq]
    b, den = np.array(b) / den[0], np.array(den) / den[0]
    return b, den


def warm_eq(audio: np.ndarray, sr: int) -> np.ndarray:
    """High-pass at 70 Hz, a little warmth at 200 Hz, slightly softer highs."""
    audio = sosfilt(butter(2, 70, btype="highpass", fs=sr, output="sos"), audio)
    b, a = _biquad_shelf(sr, 200, 1.5, "low")
    audio = lfilter(b, a, audio)
    if sr > 16000:
        b, a = _biquad_shelf(sr, 8000, -1.5, "high")
        audio = lfilter(b, a, audio)
    return audio.astype(np.float32)


def compress(audio: np.ndarray, sr: int, threshold_db: float = -24.0, ratio: float = 2.5, knee_db: float = 6.0) -> np.ndarray:
    """Soft-knee RMS compressor; expects audio levelled to about -20 LUFS."""
    alpha = np.exp(-1.0 / (0.015 * sr))  # ~15 ms RMS window
    power = lfilter([1 - alpha], [1, -alpha], audio.astype(np.float64) ** 2)
    level = 10 * np.log10(power + 1e-12)
    over = level - threshold_db
    gain = np.where(
        over <= -knee_db / 2,
        0.0,
        np.where(
            over >= knee_db / 2,
            (1 / ratio - 1) * over,
            (1 / ratio - 1) * (over + knee_db / 2) ** 2 / (2 * knee_db),
        ),
    )
    beta = np.exp(-1.0 / (0.05 * sr))  # smooth gain changes (~50 ms)
    gain = lfilter([1 - beta], [1, -beta], gain)
    return (audio * 10 ** (gain / 20)).astype(np.float32)


def limit(audio: np.ndarray, sr: int, ceiling_db: float = -1.0, window_ms: float = 5.0) -> np.ndarray:
    """Look-ahead style peak limiter: smooth gain reduction, never above the ceiling."""
    ceiling = 10 ** (ceiling_db / 20)
    peak = np.abs(audio)
    if peak.max(initial=0.0) <= ceiling:
        return audio
    need = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9))
    w = max(1, int(sr * window_ms / 1000))
    gain = minimum_filter1d(need, size=2 * w + 1)
    gain = uniform_filter1d(gain, size=w)
    out = audio * gain
    return np.clip(out, -ceiling, ceiling).astype(np.float32)


def master(audio: np.ndarray, sr: int, preset: str = "youtube") -> np.ndarray:
    p = PRESETS.get(preset, PRESETS["raw"])
    audio = np.asarray(audio, dtype=np.float32)
    if len(audio) == 0:
        return audio
    if p.eq:
        audio = warm_eq(audio, sr)
    if p.compress:
        audio = normalize_loudness(audio, sr, -20.0)
        audio = compress(audio, sr)
    if p.target_lufs is not None:
        audio = normalize_loudness(audio, sr, p.target_lufs)
    return limit(audio, sr, p.ceiling_db)


def measure(audio: np.ndarray, sr: int) -> dict:
    return {
        "lufs": round(loudness_lufs(audio, sr), 1),
        "peak_db": round(float(20 * np.log10(np.max(np.abs(audio)) + 1e-12)), 1),
        "seconds": round(len(audio) / sr, 2),
    }
