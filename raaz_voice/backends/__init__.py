"""TTS engines. Add a new model by implementing `TTSBackend` and registering it here."""

from __future__ import annotations

import importlib.util

from .base import SynthesisParams, TTSBackend, VoiceRef
from .mock import DemoBackend

__all__ = ["SynthesisParams", "TTSBackend", "VoiceRef", "available_backends", "create_backend"]


def available_backends() -> dict[str, str]:
    """Engine key -> label, for engines whose packages are installed."""
    engines = {}
    if importlib.util.find_spec("omnivoice") is not None:
        engines["omnivoice"] = "OmniVoice (k2-fsa)"
    engines["demo"] = DemoBackend.name
    return engines


def create_backend(key: str, **kwargs) -> TTSBackend:
    if key == "omnivoice":
        from .omnivoice_backend import OmniVoiceBackend

        return OmniVoiceBackend(**kwargs)
    if key == "demo":
        return DemoBackend()
    raise ValueError(f"Unknown engine '{key}'. Available: {', '.join(available_backends())}")
