"""On-disk storage for voices, the pronunciation dictionary and generation history.

Layout (default ./studio_data, or $RAAZ_VOICE_DATA):
    voices/<id>/voice.json + one WAV per emotion clip
    history/<id>/project.json + seg_XXX.wav + final.wav/.mp3 + subtitles.srt
    lexicon.json
"""

from __future__ import annotations

import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .audio.io import save_audio
from .backends.base import VoiceRef

CONSENT_STATEMENT = (
    "This is my own voice, or I have the speaker's explicit permission to clone it. "
    "یہ میری اپنی آواز ہے، یا مجھے بولنے والے کی واضح اجازت حاصل ہے۔"
)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_data_dir() -> Path:
    return Path(os.environ.get("RAAZ_VOICE_DATA", "studio_data")).resolve()


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


class Store:
    def __init__(self, root: str | Path | None = None):
        self.root = Path(root).resolve() if root else default_data_dir()
        self.voices_dir = self.root / "voices"
        self.history_dir = self.root / "history"
        self.lexicon_path = self.root / "lexicon.json"
        for d in (self.voices_dir, self.history_dir):
            d.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- voices
    def list_voices(self) -> list[dict]:
        voices = [_read(p) for p in self.voices_dir.glob("*/voice.json")]
        return sorted(voices, key=lambda v: v.get("name", "").lower())

    def get_voice(self, voice_id: str) -> dict:
        path = self.voices_dir / voice_id / "voice.json"
        if not path.exists():
            raise KeyError(f"Voice not found: {voice_id}")
        return _read(path)

    def find_voice(self, name_or_id: str) -> dict | None:
        for v in self.list_voices():
            if v["id"] == name_or_id or v["name"].strip().lower() == name_or_id.strip().lower():
                return v
        return None

    def create_voice(
        self,
        name: str,
        *,
        consent: bool,
        description: str = "",
        language: str = "ur",
        instruct: str | None = None,
    ) -> dict:
        name = name.strip()
        if not name:
            raise ValueError("Give the voice a name.")
        if self.find_voice(name):
            raise ValueError(f"A voice called '{name}' already exists.")
        kind = "design" if instruct else "clone"
        if kind == "clone" and not consent:
            raise ValueError("Please confirm consent before cloning a voice.")
        voice = {
            "id": uuid.uuid4().hex[:10],
            "name": name,
            "description": description.strip(),
            "language": language,
            "kind": kind,
            "instruct": instruct,
            "consent": {"given": bool(consent), "statement": CONSENT_STATEMENT, "at": now()} if kind == "clone" else None,
            "clips": {},
            "created": now(),
        }
        _write(self.voices_dir / voice["id"] / "voice.json", voice)
        return voice

    def add_clip(self, voice_id: str, emotion: str, audio: np.ndarray, sr: int, ref_text: str = "", report: dict | None = None) -> dict:
        voice = self.get_voice(voice_id)
        filename = f"{emotion}.wav"
        save_audio(self.voices_dir / voice_id / filename, audio, sr)
        voice["clips"][emotion] = {
            "file": filename,
            "ref_text": ref_text.strip(),
            "duration": round(len(audio) / sr, 2),
            "score": (report or {}).get("score"),
            "added": now(),
        }
        _write(self.voices_dir / voice_id / "voice.json", voice)
        return voice

    def remove_clip(self, voice_id: str, emotion: str) -> dict:
        voice = self.get_voice(voice_id)
        clip = voice["clips"].pop(emotion, None)
        if clip:
            (self.voices_dir / voice_id / clip["file"]).unlink(missing_ok=True)
        _write(self.voices_dir / voice_id / "voice.json", voice)
        return voice

    def update_voice(self, voice_id: str, **fields) -> dict:
        voice = self.get_voice(voice_id)
        voice.update({k: v for k, v in fields.items() if k in ("name", "description", "language", "instruct")})
        _write(self.voices_dir / voice_id / "voice.json", voice)
        return voice

    def delete_voice(self, voice_id: str) -> None:
        shutil.rmtree(self.voices_dir / voice_id, ignore_errors=True)

    def clip_path(self, voice: dict, emotion: str) -> Path | None:
        clip = voice["clips"].get(emotion)
        return self.voices_dir / voice["id"] / clip["file"] if clip else None

    def voice_ref(self, voice: dict | None, emotion: str | None = None) -> VoiceRef:
        """Reference for a voice: the clip for `emotion`, else neutral, else any clip."""
        if voice is None:
            return VoiceRef()
        clips = voice.get("clips", {})
        for key in (emotion, "neutral", *clips):
            if key and key in clips:
                return VoiceRef(
                    audio_path=str(self.voices_dir / voice["id"] / clips[key]["file"]),
                    ref_text=clips[key].get("ref_text") or None,
                )
        return VoiceRef(instruct=voice.get("instruct"))

    # --------------------------------------------------------------- lexicon
    def load_lexicon(self) -> dict[str, str]:
        if not self.lexicon_path.exists():
            return {}
        return _read(self.lexicon_path)

    def save_lexicon(self, lexicon: dict[str, str]) -> None:
        _write(self.lexicon_path, dict(sorted(lexicon.items())))

    def set_word(self, word: str, say: str) -> dict[str, str]:
        word, say = word.strip(), say.strip()
        if not word or not say:
            raise ValueError("Fill in both the word and how to say it.")
        lex = self.load_lexicon()
        lex[word] = say
        self.save_lexicon(lex)
        return lex

    def remove_word(self, word: str) -> dict[str, str]:
        lex = self.load_lexicon()
        lex.pop(word.strip(), None)
        self.save_lexicon(lex)
        return lex

    # --------------------------------------------------------------- history
    def new_project_dir(self) -> tuple[str, Path]:
        project_id = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        path = self.history_dir / project_id
        path.mkdir(parents=True, exist_ok=True)
        return project_id, path

    def project_dir(self, project_id: str) -> Path:
        return self.history_dir / project_id

    def save_project(self, project: dict) -> None:
        _write(self.project_dir(project["id"]) / "project.json", project)

    def load_project(self, project_id: str) -> dict:
        path = self.project_dir(project_id) / "project.json"
        if not path.exists():
            raise KeyError(f"Project not found: {project_id}")
        return _read(path)

    def list_projects(self, limit: int = 100) -> list[dict]:
        paths = sorted(self.history_dir.glob("*/project.json"), reverse=True)[:limit]
        return [_read(p) for p in paths]

    def delete_project(self, project_id: str) -> None:
        shutil.rmtree(self.project_dir(project_id), ignore_errors=True)
