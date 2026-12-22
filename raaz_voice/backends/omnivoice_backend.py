"""OmniVoice (k2-fsa) engine.

Needs a GPU in practice (Colab/Kaggle). Install: pip install omnivoice
Note: OmniVoice's code is Apache-2.0, but its README says the model weights are
CC-BY-NC (non-commercial) because of their training data.
"""

from __future__ import annotations

import dataclasses
import inspect
import logging
import os
import random

import numpy as np

from .base import SynthesisParams, TTSBackend, VoiceRef

log = logging.getLogger(__name__)

_GEN_FIELDS = (
    "num_step", "guidance_scale", "t_shift", "position_temperature",
    "class_temperature", "layer_penalty_factor", "denoise",
)


class OmniVoiceBackend(TTSBackend):
    name = "OmniVoice (k2-fsa)"
    supports_design = True

    def __init__(self, model_id: str = "k2-fsa/OmniVoice", device: str | None = None, lora_adapter: str | None = None):
        self.model_id = model_id
        self.device = device
        self.lora_adapter = lora_adapter
        self.model = None
        self.sample_rate = 24000
        self._prompts: dict[tuple, object] = {}
        self._accepted: set[str] | None = None
        self._var_kw = False

    @property
    def ready(self) -> bool:
        return self.model is not None

    def status(self) -> str:
        if not self.ready:
            return f"{self.name}: not loaded yet (loads on first use)"
        return f"{self.name}: ready on {self.device} · {self.model_id}" + (
            f" + LoRA {self.lora_adapter}" if self.lora_adapter else ""
        )

    def load(self) -> None:
        if self.model is not None:
            return
        import torch
        from omnivoice import OmniVoice

        if self.device is None:
            if torch.cuda.is_available():
                self.device = "cuda:0"
            elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
                log.warning("No GPU found: OmniVoice on CPU is very slow and not officially supported.")
        dtype = torch.float16 if self.device.startswith("cuda") else torch.float32
        self.model = OmniVoice.from_pretrained(self.model_id, device_map=self.device, dtype=dtype)
        if self.lora_adapter:
            from omnivoice.utils.lora import load_lora_adapter

            self.model = load_lora_adapter(self.model, self.lora_adapter)
        self.sample_rate = int(getattr(self.model, "sampling_rate", 24000))
        sig = inspect.signature(self.model.generate)
        self._accepted = set(sig.parameters)
        self._var_kw = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())

    def _voice_prompt(self, voice: VoiceRef):
        if not voice.audio_path:
            return None
        key = (voice.audio_path, os.path.getmtime(voice.audio_path), voice.ref_text or "")
        if key not in self._prompts:
            self._prompts[key] = self.model.create_voice_clone_prompt(
                ref_audio=voice.audio_path, ref_text=voice.ref_text or None
            )
        return self._prompts[key]

    def _split_kwargs(self, kwargs: dict) -> dict:
        """Pass settings directly when generate() accepts them, else via a generation config."""
        if self._var_kw or all(k in self._accepted for k in kwargs):
            return kwargs
        direct = {k: v for k, v in kwargs.items() if k in self._accepted}
        rest = {k: v for k, v in kwargs.items() if k not in self._accepted}
        if rest and "generation_config" in self._accepted:
            from omnivoice import OmniVoiceGenerationConfig

            names = {f.name for f in dataclasses.fields(OmniVoiceGenerationConfig)}
            direct["generation_config"] = OmniVoiceGenerationConfig(**{k: v for k, v in rest.items() if k in names})
            dropped = set(rest) - names
        else:
            dropped = set(rest)
        if dropped:
            log.warning("OmniVoice ignored unsupported settings: %s", sorted(dropped))
        return direct

    def synthesize(self, text: str, voice: VoiceRef, params: SynthesisParams) -> np.ndarray:
        self.load()
        import torch

        if params.seed is not None:
            random.seed(params.seed)
            np.random.seed(params.seed % (2**32))
            torch.manual_seed(params.seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(params.seed)

        kwargs: dict = {"text": text, "speed": params.speed}
        if params.language:
            kwargs["language"] = params.language
        kwargs.update({f: getattr(params, f) for f in _GEN_FIELDS})
        prompt = self._voice_prompt(voice)
        if prompt is not None:
            kwargs["voice_clone_prompt"] = prompt
        elif voice.instruct:
            kwargs["instruct"] = voice.instruct
        with torch.inference_mode():
            out = self.model.generate(**self._split_kwargs(kwargs))
        audio = out[0] if isinstance(out, (list, tuple)) else out
        if hasattr(audio, "detach"):
            audio = audio.detach().float().cpu().numpy()
        return np.asarray(audio, dtype=np.float32).reshape(-1)
