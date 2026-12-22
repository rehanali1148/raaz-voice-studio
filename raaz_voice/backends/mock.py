"""Demo engine: makes speech-like placeholder audio so the studio runs without a GPU."""

from __future__ import annotations

import hashlib

import numpy as np

from .base import SynthesisParams, TTSBackend, VoiceRef


class DemoBackend(TTSBackend):
    name = "Demo engine (no model, placeholder sound)"
    sample_rate = 24000
    supports_design = True

    def synthesize(self, text: str, voice: VoiceRef, params: SynthesisParams) -> np.ndarray:
        words = max(1, len(text.split()))
        seconds = (0.32 * words + 0.3) / max(params.speed, 0.3)
        key = f"{voice.audio_path}|{voice.instruct}|{params.seed}|{text}"
        rng = np.random.default_rng(int(hashlib.md5(key.encode()).hexdigest()[:8], 16))
        sr = self.sample_rate
        t = np.arange(int(seconds * sr)) / sr
        f0 = 110 + 90 * rng.random() + 12 * np.sin(2 * np.pi * 0.7 * t)       # pitch with drift
        phase = 2 * np.pi * np.cumsum(f0) / sr
        tone = sum(np.sin(k * phase) / k for k in range(1, 8))                   # buzzy "voice"
        syllables = 0.5 * (1 - np.cos(2 * np.pi * 4.0 * t))                      # ~4 syllables/s
        envelope = np.minimum(1.0, np.minimum(t, t[-1] - t) / 0.05)
        noise = 0.05 * rng.standard_normal(len(t)) * (1 + params.class_temperature)
        audio = (tone * syllables + noise) * envelope
        audio = audio / (np.max(np.abs(audio)) + 1e-9) * 0.5
        return audio.astype(np.float32)
