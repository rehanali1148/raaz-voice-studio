"""Check and clean the reference clip a voice is cloned from."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
from scipy.signal import butter, sosfilt

from .analysis import frame_db, normalize_loudness, trim_silence

# OmniVoice recommends 3-10 s references; longer ones slow it down and can hurt cloning.
MIN_SECONDS = 3.0
IDEAL_MAX_SECONDS = 10.0


@dataclass
class ReferenceReport:
    duration_s: float
    peak: float
    clipping_pct: float
    level_dbfs: float
    snr_db: float
    speech_pct: float
    score: int
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)

    def summary(self) -> str:
        lines = [
            f"Score: {self.score}/100",
            f"Length: {self.duration_s:.1f} s · Level: {self.level_dbfs:.0f} dBFS · "
            f"Noise gap (SNR): {self.snr_db:.0f} dB · Clipping: {self.clipping_pct:.2f}%",
        ]
        if self.warnings:
            lines += ["", *[f"⚠️ {w}" for w in self.warnings]]
        else:
            lines += ["", "✅ کلپ اچھا ہے — clip looks good."]
        return "\n".join(lines)


def analyze_reference(audio: np.ndarray, sr: int) -> ReferenceReport:
    duration = len(audio) / sr if sr else 0.0
    peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
    clipping = float(np.mean(np.abs(audio) >= 0.999) * 100) if len(audio) else 0.0
    db = frame_db(audio, sr) if len(audio) else np.array([-120.0])
    noise_floor = float(np.percentile(db, 10))
    speech_level = float(np.percentile(db, 90))
    snr = speech_level - noise_floor
    speech_pct = float(np.mean(db > noise_floor + 0.5 * max(snr, 1)) * 100)

    score = 100
    warnings: list[str] = []
    if duration < MIN_SECONDS:
        score -= 40
        warnings.append(f"کلپ بہت چھوٹا ہے — clip is {duration:.1f} s; use at least {MIN_SECONDS:.0f} s.")
    elif duration > 20:
        score -= 10
        warnings.append(f"کلپ لمبا ہے — clip is {duration:.0f} s; the best 10 s will be used.")
    if clipping > 0.1:
        score -= 25
        warnings.append("آواز پھٹ رہی ہے — the recording is clipping. Record a little quieter.")
    if speech_level < -35:
        score -= 15
        warnings.append("آواز بہت دھیمی ہے — the recording is very quiet. Move closer to the mic.")
    if snr < 15:
        score -= 30
        warnings.append("پس منظر میں کافی شور ہے — lots of background noise. Record in a quieter room.")
    elif snr < 25:
        score -= 10
        warnings.append("ہلکا سا شور ہے — some background noise; a quieter room will clone better.")
    if speech_pct < 40:
        score -= 10
        warnings.append("کلپ میں خاموشی زیادہ ہے — the clip is mostly silence.")
    return ReferenceReport(
        duration_s=round(duration, 2),
        peak=round(peak, 3),
        clipping_pct=round(clipping, 3),
        level_dbfs=round(speech_level, 1),
        snr_db=round(snr, 1),
        speech_pct=round(speech_pct, 1),
        score=max(0, score),
        warnings=warnings,
    )


def _best_cut(audio: np.ndarray, sr: int, max_seconds: float) -> np.ndarray:
    """Cut to at most `max_seconds`, ending in a pause rather than mid-word."""
    limit = int(max_seconds * sr)
    if len(audio) <= limit:
        return audio
    lo = int(max(MIN_SECONDS, max_seconds * 0.6) * sr)
    window = audio[lo:limit]
    db = frame_db(window, sr)
    cut = lo + int(np.argmin(db)) * int(sr * 0.01)
    return audio[: max(cut, lo)]


def clean_reference(audio: np.ndarray, sr: int, max_seconds: float = IDEAL_MAX_SECONDS) -> np.ndarray:
    """Remove DC and rumble, trim silence, cut to length and level to -20 LUFS.

    Deliberately no heavy noise reduction: models copy denoiser artifacts.
    """
    audio = np.asarray(audio, dtype=np.float32)
    audio = audio - float(np.mean(audio)) if len(audio) else audio
    sos = butter(2, 60, btype="highpass", fs=sr, output="sos")
    audio = sosfilt(sos, audio).astype(np.float32)
    audio = trim_silence(audio, sr, threshold_db=-45, margin_ms=60)
    audio = _best_cut(audio, sr, max_seconds)
    audio = normalize_loudness(audio, sr, -20.0)
    fade = min(len(audio) // 4, int(0.02 * sr))
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        audio[:fade] *= ramp
        audio[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
    if peak > 0.98:
        audio *= 0.98 / peak
    return audio
