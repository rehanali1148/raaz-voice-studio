"""Load and save audio as mono float32 numpy arrays."""

from __future__ import annotations

import shutil
import subprocess
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def to_mono(audio: np.ndarray) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 2:
        # soundfile returns (frames, channels)
        audio = audio.mean(axis=1)
    return audio


def resample(audio: np.ndarray, sr_from: int, sr_to: int) -> np.ndarray:
    if sr_from == sr_to:
        return audio.astype(np.float32, copy=False)
    g = gcd(int(sr_from), int(sr_to))
    return resample_poly(audio, sr_to // g, sr_from // g).astype(np.float32)


def _ffmpeg_decode(path: Path, sr: int) -> np.ndarray:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(f"Can't read {path.name}: install ffmpeg or upload WAV/FLAC/MP3.")
    cmd = [ffmpeg, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def load_audio(path: str | Path, target_sr: int = 24000) -> np.ndarray:
    """Read any common audio file as mono float32 at `target_sr`."""
    path = Path(path)
    try:
        data, sr = sf.read(str(path), dtype="float32", always_2d=False)
        return resample(to_mono(data), sr, target_sr)
    except Exception:
        return _ffmpeg_decode(path, target_sr)


def save_audio(path: str | Path, audio: np.ndarray, sr: int) -> Path:
    """Write WAV (16-bit) or MP3 depending on the file extension."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    audio = np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0)
    if path.suffix.lower() == ".mp3":
        try:
            sf.write(str(path), audio, sr, format="MP3")
            return path
        except Exception:
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                raise RuntimeError("MP3 export needs libsndfile with MP3 support or ffmpeg.")
            wav_tmp = path.with_suffix(".tmp.wav")
            sf.write(str(wav_tmp), audio, sr, subtype="PCM_16")
            subprocess.run(
                [ffmpeg, "-v", "error", "-y", "-i", str(wav_tmp), "-b:a", "192k", str(path)], check=True
            )
            wav_tmp.unlink(missing_ok=True)
            return path
    sf.write(str(path), audio, sr, subtype="PCM_16")
    return path
