"""The interface every TTS engine implements, so the studio never depends on one model."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

import numpy as np


@dataclass
class VoiceRef:
    """What to sound like: a reference clip, or a voice-design description."""

    audio_path: str | None = None
    ref_text: str | None = None
    instruct: str | None = None  # e.g. "female, young adult, moderate pitch"


@dataclass
class SynthesisParams:
    """Generation settings. Names and defaults follow OmniVoice's generate()."""

    language: str | None = "ur"
    speed: float = 1.0
    num_step: int = 32                 # quality: more steps = slower, usually cleaner
    guidance_scale: float = 2.0        # similarity: how strongly it follows text + voice
    t_shift: float = 0.1
    position_temperature: float = 5.0
    class_temperature: float = 0.0     # variation: 0 = most stable
    layer_penalty_factor: float = 5.0
    denoise: bool = True
    seed: int | None = None

    def as_dict(self) -> dict:
        return asdict(self)


class TTSBackend(ABC):
    name: str = "backend"
    sample_rate: int = 24000
    supports_cloning: bool = True
    supports_design: bool = False

    def load(self) -> None:
        """Load model weights. Called lazily before the first synthesis."""

    @property
    def ready(self) -> bool:
        return True

    def status(self) -> str:
        return f"{self.name}: {'ready' if self.ready else 'not loaded'}"

    @abstractmethod
    def synthesize(self, text: str, voice: VoiceRef, params: SynthesisParams) -> np.ndarray:
        """Return mono float32 audio at `self.sample_rate`."""
