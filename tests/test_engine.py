import numpy as np
import pytest

from raaz_voice.backends import SynthesisParams
from raaz_voice.engine import Studio, StudioSettings, project_title
from raaz_voice.storage import Store


@pytest.fixture
def studio(tmp_path):
    return Studio(Store(tmp_path / "data"))


def make_voice(studio, name="میری آواز"):
    voice = studio.store.create_voice(name, consent=True)
    t = np.arange(24000 * 5) / 24000
    clip = (0.2 * np.sin(2 * np.pi * 140 * t)).astype(np.float32)
    studio.store.add_clip(voice["id"], "neutral", clip, 24000, ref_text="یہ میری آواز ہے")
    studio.store.add_clip(voice["id"], "happy", clip, 24000)
    return studio.store.get_voice(voice["id"])


def test_cloning_requires_consent(studio):
    with pytest.raises(ValueError):
        studio.store.create_voice("بغیر اجازت", consent=False)
    designed = studio.store.create_voice("ڈیزائن", consent=False, instruct="female, young adult")
    assert designed["kind"] == "design"


def test_plan_normalizes_and_picks_emotion_clip(studio):
    voice = make_voice(studio)
    settings = StudioSettings(voice_id=voice["id"])
    plan = studio.plan("قیمت 15% کم ہے۔ [happy] آج سیل ہے۔", settings)
    assert plan[0]["model_text"] == "قیمت پندرہ فیصد کم ہے۔"
    assert plan[1]["emotion"] == "happy"
    ref = studio.store.voice_ref(voice, "happy")
    assert ref.audio_path.endswith("happy.wav")
    assert studio.store.voice_ref(voice, "angry").audio_path.endswith("neutral.wav")


def test_generate_reroll_and_history(studio):
    voice = make_voice(studio)
    settings = StudioSettings(voice_id=voice["id"], output_format="mp3", synthesis=SynthesisParams(seed=7))
    project = studio.generate("پہلا جملہ یہاں ہے۔ دوسرا جملہ یہاں ہے۔ تیسرا جملہ یہاں ہے۔", settings)
    assert len(project["chunks"]) == 3
    assert all(c["seed"] == 7 for c in project["chunks"])
    assert studio.output_path(project, "wav").exists()
    assert studio.output_path(project, "mp3").exists()
    assert "-->" in studio.output_path(project, "srt").read_text(encoding="utf-8")

    updated = studio.reroll(project["id"], 1, new_text="دوسرا جملہ اب بدل گیا ہے۔")
    assert updated["chunks"][1]["text"] == "دوسرا جملہ اب بدل گیا ہے۔"
    assert updated["chunks"][1]["takes"] == 2
    assert updated["chunks"][1]["seed"] != 7
    assert studio.store.list_projects()[0]["id"] == project["id"]


def test_dialogue_uses_each_speakers_voice(studio):
    ali = make_voice(studio, "علی")
    sara = make_voice(studio, "سارہ")
    plan = studio.plan("علی: السلام علیکم بھائی کیسے ہو؟\nسارہ: میں بالکل ٹھیک ہوں۔", StudioSettings())
    assert [p["voice_id"] for p in plan] == [ali["id"], sara["id"]]


def test_project_title_drops_markup_and_cuts_at_a_word():
    assert project_title("\n[happy] {کل|کُل} آنا ہے۔ [pause 1]\nدوسری لائن") == "کل آنا ہے۔"
    long = "لفظ " * 30
    title = project_title(long)
    assert title.endswith("…") and len(title) <= 61 and not title[:-1].endswith(" ")
    assert project_title("[pause 2]") == "Untitled"


def test_lexicon_is_used(studio):
    studio.store.set_word("Raaz", "راز")
    plan = studio.plan("Raaz اسٹوڈیو بہت اچھا ہے۔", StudioSettings())
    assert plan[0]["model_text"].startswith("راز")
