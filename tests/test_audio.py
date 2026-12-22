import numpy as np
import pytest

from raaz_voice.audio.analysis import loudness_lufs
from raaz_voice.audio.io import load_audio, save_audio
from raaz_voice.audio.mastering import master
from raaz_voice.audio.reference import analyze_reference, clean_reference, prepare_reference
from raaz_voice.audio.stitch import stitch
from raaz_voice.audio.subtitles import make_srt, strip_markup

SR = 24000


def voice_like(seconds, freq=150.0, amp=0.3, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    env = 0.5 * (1 - np.cos(2 * np.pi * 3.0 * t))
    return (amp * env * np.sin(2 * np.pi * freq * t) + 0.002 * rng.standard_normal(len(t))).astype(np.float32)


def test_stitch_inserts_exact_pauses_and_returns_timings():
    a, b = voice_like(1.0), voice_like(1.5, seed=1)
    audio, timings = stitch([a, b], [500, 0], SR, room_tone=False)
    assert len(timings) == 2
    gap = timings[1][0] - timings[0][1]
    assert abs(gap - 0.5) < 0.01
    assert abs(len(audio) / SR - timings[1][1]) < 0.01


def test_master_hits_loudness_target_and_ceiling():
    audio = voice_like(6.0, amp=0.05)
    out = master(audio, SR, "youtube")
    assert abs(loudness_lufs(out, SR) - (-14.0)) < 1.5
    assert np.max(np.abs(out)) <= 10 ** (-1.5 / 20) + 1e-6


def test_raw_preset_leaves_level_alone():
    audio = voice_like(3.0, amp=0.2)
    out = master(audio, SR, "raw")
    assert np.allclose(out, audio)


def test_reference_report_flags_clipping_and_short_clips():
    clipped = np.clip(voice_like(5.0, amp=3.0), -1, 1)
    report = analyze_reference(clipped, SR)
    assert any("clipping" in w for w in report.warnings)
    short = analyze_reference(voice_like(1.5), SR)
    assert any("at least" in w for w in short.warnings)
    assert short.score < 70


def test_clean_reference_trims_and_limits_length():
    audio = np.concatenate([np.zeros(SR), voice_like(14.0), np.zeros(SR)])
    cleaned = clean_reference(audio, SR, max_seconds=10.0)
    assert len(cleaned) / SR <= 10.0
    assert np.max(np.abs(cleaned)) <= 0.98 + 1e-6


def test_clip_with_transcript_is_never_cut():
    # A transcript must match the audio word for word, so cutting would break it.
    audio = np.concatenate([np.zeros(SR), voice_like(12.0), np.zeros(SR)])
    kept = prepare_reference(audio, SR, clean=True, has_transcript=True)
    assert len(kept) / SR > 11.5
    cut = prepare_reference(audio, SR, clean=True, has_transcript=False)
    assert len(cut) / SR <= 10.0


def test_overlong_clip_with_transcript_is_refused():
    with pytest.raises(ValueError, match="transcript"):
        prepare_reference(voice_like(25.0), SR, clean=True, has_transcript=True)


def test_wav_and_mp3_roundtrip(tmp_path):
    audio = voice_like(2.0)
    save_audio(tmp_path / "x.wav", audio, SR)
    back = load_audio(tmp_path / "x.wav", SR)
    assert abs(len(back) - len(audio)) < 10
    save_audio(tmp_path / "x.mp3", audio, SR)
    assert (tmp_path / "x.mp3").stat().st_size > 1000


def test_srt_format_and_tag_cleanup():
    srt = make_srt([(0.0, 1.25, "[laughter] پہلا {کل|کُل} جملہ"), (1.75, 3.5, "دوسرا")])
    assert "00:00:00,000 --> 00:00:01,250" in srt
    assert "پہلا کل جملہ" in srt
    assert "[laughter]" not in srt


def test_strip_markup_removes_break_tags():
    assert strip_markup('ایک <break time="1s"/> دو [pause 2] تین') == "ایک دو تین"
