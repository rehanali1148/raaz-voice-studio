"""The studio engine: script -> chunks -> normalized text -> speech -> stitched, mastered audio."""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field
from typing import Callable

import numpy as np

from .audio.io import load_audio, save_audio
from .audio.mastering import PRESETS, master, measure
from .audio.stitch import stitch
from .audio.subtitles import make_srt, strip_markup
from .backends import SynthesisParams, TTSBackend, create_backend
from .normalizer import NormalizeOptions, normalize
from .normalizer.chunker import ChunkOptions, split_script
from .storage import Store, now

Progress = Callable[[float, str], None]


def project_title(script: str, limit: int = 60) -> str:
    """First line of the script with markup removed, cut at a word boundary."""
    for line in script.splitlines():
        text = strip_markup(line)
        if text:
            if len(text) <= limit:
                return text
            cut = text[:limit].rsplit(" ", 1)[0]
            return cut + "…"
    return "Untitled"


@dataclass
class StudioSettings:
    engine: str = "demo"
    voice_id: str | None = None
    emotion: str = "neutral"
    synthesis: SynthesisParams = field(default_factory=SynthesisParams)
    text: NormalizeOptions = field(default_factory=NormalizeOptions)
    chunking: ChunkOptions = field(default_factory=ChunkOptions)
    preset: str = "youtube"
    output_format: str = "wav"
    room_tone: bool = True

    def as_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "StudioSettings":
        return cls(
            engine=d.get("engine", "demo"),
            voice_id=d.get("voice_id"),
            emotion=d.get("emotion", "neutral"),
            synthesis=SynthesisParams(**d.get("synthesis", {})),
            text=NormalizeOptions(**d.get("text", {})),
            chunking=ChunkOptions(**d.get("chunking", {})),
            preset=d.get("preset", "youtube"),
            output_format=d.get("output_format", "wav"),
            room_tone=d.get("room_tone", True),
        )


class Studio:
    def __init__(self, store: Store, backend_options: dict | None = None):
        self.store = store
        self.backend_options = backend_options or {}
        self._backends: dict[str, TTSBackend] = {}

    def backend(self, key: str) -> TTSBackend:
        if key not in self._backends:
            self._backends[key] = create_backend(key, **self.backend_options.get(key, {}))
        return self._backends[key]

    # ------------------------------------------------------------- preview
    def plan(self, script: str, settings: StudioSettings) -> list[dict]:
        """Chunks with their normalized text, voice and emotion, without generating audio."""
        voices = self.store.list_voices()
        speakers = {v["name"] for v in voices}
        lexicon = self.store.load_lexicon()
        norm_opts = settings.text
        if settings.synthesis.language and settings.synthesis.language != norm_opts.lang:
            norm_opts = NormalizeOptions(**{**asdict(norm_opts), "lang": settings.synthesis.language})
        plan = []
        for i, chunk in enumerate(split_script(script, settings.chunking, speakers)):
            result = normalize(chunk.text, norm_opts, lexicon)
            voice = self.store.find_voice(chunk.speaker) if chunk.speaker else (
                self.store.find_voice(settings.voice_id) if settings.voice_id else None
            )
            plan.append(
                {
                    "index": i,
                    "text": chunk.text,
                    "model_text": result.text,
                    "changes": result.changes,
                    "unknown_english": result.unknown_english,
                    "pause_after_ms": chunk.pause_after_ms,
                    "emotion": chunk.emotion or settings.emotion,
                    "speaker": chunk.speaker,
                    "voice_id": voice["id"] if voice else None,
                }
            )
        return plan

    # ------------------------------------------------------------ generate
    def _synth(self, backend: TTSBackend, item: dict, settings: StudioSettings, seed: int) -> np.ndarray:
        voice = self.store.get_voice(item["voice_id"]) if item.get("voice_id") else None
        ref = self.store.voice_ref(voice, item.get("emotion"))
        params = SynthesisParams(**{**settings.synthesis.as_dict(), "seed": seed})
        audio = backend.synthesize(item["model_text"], ref, params)
        if audio.size == 0:
            raise RuntimeError(f"Sentence {item['index'] + 1} came back empty.")
        return audio

    def generate(self, script: str, settings: StudioSettings, progress: Progress | None = None) -> dict:
        if not script or not script.strip():
            raise ValueError("Write or paste some text first.")
        plan = self.plan(script, settings)
        if not plan:
            raise ValueError("Nothing to read in this text.")
        backend = self.backend(settings.engine)
        if not backend.ready:
            if progress:
                progress(0.0, "Loading the voice model (first time takes a minute)...")
            backend.load()
        project_id, folder = self.store.new_project_dir()
        fixed_seed = settings.synthesis.seed
        for n, item in enumerate(plan):
            if progress:
                progress(n / len(plan), f"Sentence {n + 1} of {len(plan)}")
            seed = fixed_seed if fixed_seed is not None else random.randint(0, 2**31 - 1)
            audio = self._synth(backend, item, settings, seed)
            filename = f"seg_{n:03d}.wav"
            save_audio(folder / filename, audio, backend.sample_rate)
            item.update(seed=seed, file=filename, duration=round(len(audio) / backend.sample_rate, 2), takes=1)
        project = {
            "id": project_id,
            "created": now(),
            "title": project_title(script),
            "script": script,
            "settings": settings.as_dict(),
            "engine": backend.name,
            "sample_rate": backend.sample_rate,
            "chunks": plan,
        }
        if progress:
            progress(0.97, "Mixing and mastering...")
        return self.render(project)

    def reroll(self, project_id: str, index: int, new_text: str | None = None, seed: int | None = None) -> dict:
        """Regenerate one sentence (optionally with edited text) and re-mix the project."""
        project = self.store.load_project(project_id)
        settings = StudioSettings.from_dict(project["settings"])
        item = project["chunks"][index]
        if new_text is not None and new_text.strip() and new_text.strip() != item["text"]:
            norm_opts = settings.text
            if settings.synthesis.language and settings.synthesis.language != norm_opts.lang:
                norm_opts = NormalizeOptions(**{**asdict(norm_opts), "lang": settings.synthesis.language})
            result = normalize(new_text.strip(), norm_opts, self.store.load_lexicon())
            item.update(text=new_text.strip(), model_text=result.text, changes=result.changes,
                        unknown_english=result.unknown_english)
        backend = self.backend(settings.engine)
        seed = seed if seed is not None else random.randint(0, 2**31 - 1)
        audio = self._synth(backend, item, settings, seed)
        save_audio(self.store.project_dir(project_id) / item["file"], audio, backend.sample_rate)
        item.update(seed=seed, duration=round(len(audio) / backend.sample_rate, 2), takes=item.get("takes", 1) + 1)
        return self.render(project)

    def render(self, project: dict, preset: str | None = None, output_format: str | None = None) -> dict:
        """Stitch the saved sentences, master, and write final audio + subtitles."""
        folder = self.store.project_dir(project["id"])
        sr = int(project["sample_rate"])
        settings = project["settings"]
        if preset:
            settings["preset"] = preset
        if output_format:
            settings["output_format"] = output_format
        segments = [load_audio(folder / c["file"], sr) for c in project["chunks"]]
        pauses = [c["pause_after_ms"] for c in project["chunks"]]
        mix, timings = stitch(segments, pauses, sr, room_tone=settings.get("room_tone", True))
        mastered = master(mix, sr, settings.get("preset", "youtube"))
        for old in ("final.wav", "final.mp3"):
            (folder / old).unlink(missing_ok=True)
        outputs = {"wav": "final.wav"}
        save_audio(folder / "final.wav", mastered, sr)
        if settings.get("output_format") == "mp3":
            save_audio(folder / "final.mp3", mastered, sr)
            outputs["mp3"] = "final.mp3"
        srt = make_srt([(s, e, c["text"]) for (s, e), c in zip(timings, project["chunks"])])
        (folder / "subtitles.srt").write_text(srt, encoding="utf-8")
        outputs["srt"] = "subtitles.srt"
        for (start, end), c in zip(timings, project["chunks"]):
            c["start"], c["end"] = round(start, 2), round(end, 2)
        project["outputs"] = outputs
        project["stats"] = {**measure(mastered, sr), "preset": PRESETS[settings.get("preset", "youtube")].label}
        project["updated"] = now()
        self.store.save_project(project)
        return project

    def output_path(self, project: dict, kind: str):
        name = project.get("outputs", {}).get(kind)
        return self.store.project_dir(project["id"]) / name if name else None
