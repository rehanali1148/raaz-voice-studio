"""Raaz Voice Studio: an ElevenLabs-style web studio for Urdu, built with Gradio."""

from __future__ import annotations

import functools
import inspect
import shutil
import tempfile
import traceback
from pathlib import Path

import gradio as gr

from ..audio.io import load_audio, save_audio
from ..audio.mastering import PRESETS
from ..audio.reference import analyze_reference, prepare_reference
from ..backends import SynthesisParams, VoiceRef, available_backends
from ..engine import Studio, StudioSettings
from ..normalizer import NormalizeOptions, normalize
from ..normalizer.chunker import ChunkOptions
from ..storage import CONSENT_STATEMENT

CSS = (Path(__file__).with_name("theme.css")).read_text(encoding="utf-8")

EMOTION_CHOICES = [
    ("Neutral · عام", "neutral"),
    ("Happy · خوش", "happy"),
    ("Sad · اداس", "sad"),
    ("Angry · غصہ", "angry"),
    ("Excited · پرجوش", "excited"),
    ("Calm · پرسکون", "calm"),
    ("Serious · سنجیدہ", "serious"),
    ("Whisper · سرگوشی", "whisper"),
]
LANGUAGE_CHOICES = [("Urdu · اردو", "ur"), ("English", "en"), ("Auto-detect", "")]
PRESET_CHOICES = [(p.label, key) for key, p in PRESETS.items()]

SAMPLE_SCRIPT = (
    "السلام علیکم! آج 22/12/2026 ہے اور میں آپ کو اپنے نئے mobile کے بارے میں بتانا چاہتا ہوں۔\n"
    "اس کی قیمت Rs. 1,500 کم ہو گئی ہے، یعنی تقریباً 15% کی بچت۔ [pause 0.5]\n\n"
    "[happy] سچ پوچھیں تو میں بہت خوش ہوں! میٹنگ 3:30 بجے ہے، وقت پر آ جائیے گا۔"
)

MARKUP_HELP = """
**Script markup · اسکرپٹ کے اشارے**

| Write | Effect |
| :--- | :--- |
| `[pause 1.5]` · `[وقفہ 1.5]` · `<break time="700ms"/>` | Exact pause (seconds, or ms) |
| `[happy]` `[خوش]` `[sad]` `[اداس]` `[angry]` `[excited]` `[calm]` `[serious]` `[whisper]` | Emotion from here on. Uses that emotion's clip from the voice, if you recorded one |
| `علی: آپ کیسے ہیں؟` | Dialogue: the line is spoken by your saved voice called *علی* |
| `{کل\\|کُل}` | Say *کُل* here, but show *کل* in subtitles |
| `[laughter]` `[sigh]` | OmniVoice sound tags (trained mostly on Chinese/English; may not work in Urdu) |
| Blank line | Paragraph pause |

Numbers, dates, times, money, ﷺ and English words are converted to spoken Urdu automatically. Use **Preview text** to see exactly what the model will read.
"""


def _friendly(fn):
    """Show errors as a message in the UI instead of a stack trace."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except gr.Error:
            raise
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            raise gr.Error(str(exc) or exc.__class__.__name__)

    return wrapper


def build_app(studio: Studio, default_engine: str = "demo") -> tuple[gr.Blocks, dict]:
    store = studio.store
    engines = available_backends()
    if default_engine not in engines:
        default_engine = next(iter(engines))
    # Previews live inside the data folder, which the studio is allowed to serve.
    for old in store.root.glob("preview_*"):
        shutil.rmtree(old, ignore_errors=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="preview_", dir=store.root))

    # ------------------------------------------------------------ helpers
    def voice_choices():
        out = [("🎲 Auto voice (no reference)", "")]
        for v in store.list_voices():
            if v["kind"] == "design":
                out.append((f"🎨 {v['name']} · designed", v["id"]))
            else:
                emotions = ", ".join(v["clips"]) or "no clips yet"
                out.append((f"🎙️ {v['name']} · {emotions}", v["id"]))
        return out

    def voice_name(voice_id):
        if not voice_id:
            return "Auto"
        try:
            return store.get_voice(voice_id)["name"]
        except KeyError:
            return "?"

    def build_settings(
        engine, voice, emotion, language, speed, similarity, variation, quality, seed,
        english_mode, number_style, salawat, strip_aerab,
        comma_ms, sentence_ms, paragraph_ms, max_words,
        preset, out_format, room_tone, t_shift, pos_temp, layer_penalty, denoise,
    ) -> StudioSettings:
        seed_val = int(seed) if seed is not None and int(seed) >= 0 else None
        return StudioSettings(
            engine=engine,
            voice_id=voice or None,
            emotion=emotion or "neutral",
            synthesis=SynthesisParams(
                language=language or None,
                speed=float(speed),
                num_step=int(quality),
                guidance_scale=float(similarity),
                t_shift=float(t_shift),
                position_temperature=float(pos_temp),
                class_temperature=float(variation),
                layer_penalty_factor=float(layer_penalty),
                denoise=bool(denoise),
                seed=seed_val,
            ),
            text=NormalizeOptions(
                lang=language or "ur",
                english_mode=english_mode,
                number_style=number_style,
                salawat=salawat,
                strip_diacritics=bool(strip_aerab),
            ),
            chunking=ChunkOptions(
                max_words=int(max_words),
                clause_pause_ms=int(comma_ms),
                sentence_pause_ms=int(sentence_ms),
                paragraph_pause_ms=int(paragraph_ms),
            ),
            preset=preset,
            output_format=out_format,
            room_tone=bool(room_tone),
        )

    def project_view(project, selected=0):
        folder = store.project_dir(project["id"])
        files = [str(studio.output_path(project, k)) for k in ("mp3", "wav", "srt") if studio.output_path(project, k)]
        rows = [
            [c["index"] + 1, c["text"], f"{c.get('duration', 0):.1f}s", c.get("emotion") or "", voice_name(c.get("voice_id")), c.get("takes", 1)]
            for c in project["chunks"]
        ]
        choices = [(f"{c['index'] + 1}. {c['text'][:50]}", c["index"]) for c in project["chunks"]]
        selected = min(int(selected or 0), len(project["chunks"]) - 1)
        chunk = project["chunks"][selected]
        stats = project.get("stats", {})
        stats_md = (
            f"**{stats.get('seconds', 0):.1f} s** · {stats.get('lufs', '?')} LUFS · peak {stats.get('peak_db', '?')} dB · "
            f"{stats.get('preset', '')} · {len(project['chunks'])} sentences · engine: {project.get('engine', '')}"
        )
        return (
            str(studio.output_path(project, "wav")),
            files,
            stats_md,
            rows,
            gr.update(choices=choices, value=selected),
            project["id"],
            str(folder / chunk["file"]),
            chunk["text"],
        )

    # ----------------------------------------------------------- handlers
    @_friendly
    def on_count(script):
        words = len(script.split())
        return f"<span class='counter'>{len(script)} characters · {words} words · about {words * 0.4:.0f} s of speech</span>"

    @_friendly
    def on_preview(script, *setting_values):
        settings = build_settings(*setting_values)
        plan = studio.plan(script, settings)
        rows = [
            [p["index"] + 1, p["text"], p["model_text"], p["emotion"], voice_name(p["voice_id"]), p["pause_after_ms"]]
            for p in plan
        ]
        changes, unknown = [], []
        for p in plan:
            for a, b in p["changes"]:
                if (a, b) not in changes:
                    changes.append((a, b))
            unknown += [w for w in p["unknown_english"] if w not in unknown]
        md = [f"**{len(plan)} sentences.**"]
        if changes:
            md.append("**Converted:** " + " · ".join(f"`{a}` → {b}" for a, b in changes[:40]))
        if unknown:
            md.append(
                "**English words kept as written:** " + ", ".join(f"`{w}`" for w in unknown)
                + " — add them in the *Pronunciation* tab to control how they're said."
            )
        return rows, "\n\n".join(md)

    @_friendly
    def on_generate(script, *setting_values, progress=gr.Progress()):
        settings = build_settings(*setting_values)
        project = studio.generate(script, settings, progress=lambda f, d: progress(f, desc=d))
        return project_view(project)

    @_friendly
    def on_select_sentence(project_id, index):
        if not project_id or index is None:
            return None, ""
        project = store.load_project(project_id)
        chunk = project["chunks"][int(index)]
        return str(store.project_dir(project_id) / chunk["file"]), chunk["text"]

    @_friendly
    def on_reroll(project_id, index):
        if not project_id:
            raise gr.Error("Generate something first.")
        return project_view(studio.reroll(project_id, int(index)), selected=index)

    @_friendly
    def on_edit_regen(project_id, index, new_text):
        if not project_id:
            raise gr.Error("Generate something first.")
        return project_view(studio.reroll(project_id, int(index), new_text=new_text), selected=index)

    # voices ---------------------------------------------------------------
    @_friendly
    def on_check_clip(audio_path, clean, ref_text):
        if not audio_path:
            raise gr.Error("Upload or record a clip first.")
        sr = 24000
        audio = load_audio(audio_path, sr)
        report = analyze_reference(audio, sr)
        processed = prepare_reference(audio, sr, clean=clean, has_transcript=bool((ref_text or "").strip()))
        out = save_audio(tmp_dir / f"checked_{Path(audio_path).stem}.wav", processed, sr)
        return report.summary() + f"\n\nSaved clip will be {len(processed) / sr:.1f} s.", str(out)

    @_friendly
    def on_save_clip(name, description, audio_path, emotion, ref_text, consent, clean):
        if not audio_path:
            raise gr.Error("Upload or record a clip first.")
        if not consent:
            raise gr.Error("Please tick the consent box: only clone your own voice or one you have permission for.")
        sr = 24000
        audio = load_audio(audio_path, sr)
        report = analyze_reference(audio, sr)
        audio = prepare_reference(audio, sr, clean=clean, has_transcript=bool((ref_text or "").strip()))
        voice = store.find_voice(name or "")
        created = voice is None
        if created:
            voice = store.create_voice(name or "", consent=True, description=description or "")
        elif voice["kind"] == "design":
            raise gr.Error(f"'{voice['name']}' is a designed voice; pick another name for a recorded voice.")
        voice = store.add_clip(voice["id"], emotion, audio, sr, ref_text or "", report.as_dict())
        msg = (
            f"✅ {'Created voice' if created else 'Added clip to'} **{voice['name']}** · emotion: {emotion} · "
            f"{len(audio) / sr:.1f} s · quality score {report.score}/100"
        )
        return msg, gr.update(choices=voice_choices(), value=voice["id"]), gr.update(choices=voice_choices(), value=voice["id"])

    @_friendly
    def on_select_voice(voice_id):
        if not voice_id:
            return "Pick a voice to see its clips.", gr.update(choices=[], value=None), None
        voice = store.get_voice(voice_id)
        lines = [f"### {voice['name']}", voice.get("description") or ""]
        if voice["kind"] == "design":
            lines.append(f"Designed voice · `{voice.get('instruct')}`")
        else:
            consent = voice.get("consent") or {}
            lines.append(f"Recorded voice · consent confirmed {consent.get('at', '?')}")
            for emo, clip in voice["clips"].items():
                score = clip.get("score")
                lines.append(
                    f"- **{emo}** · {clip['duration']} s · score {score if score is not None else '?'}"
                    + (f" · transcript: {clip['ref_text']}" if clip.get("ref_text") else " · no transcript (auto)")
                )
        emotions = list(voice["clips"])
        first = emotions[0] if emotions else None
        audio = str(store.clip_path(voice, first)) if first else None
        return "\n".join(lines), gr.update(choices=emotions, value=first), audio

    @_friendly
    def on_play_clip(voice_id, emotion):
        if not voice_id or not emotion:
            return None
        path = store.clip_path(store.get_voice(voice_id), emotion)
        return str(path) if path else None

    @_friendly
    def on_remove_clip(voice_id, emotion):
        if not voice_id or not emotion:
            raise gr.Error("Pick a voice and a clip.")
        store.remove_clip(voice_id, emotion)
        details, emo_update, audio = on_select_voice(voice_id)
        return details, emo_update, audio, gr.update(choices=voice_choices()), gr.update(choices=voice_choices())

    @_friendly
    def on_delete_voice(voice_id):
        if not voice_id:
            raise gr.Error("Pick a voice first.")
        name = store.get_voice(voice_id)["name"]
        store.delete_voice(voice_id)
        return (
            f"🗑️ Deleted **{name}**.",
            gr.update(choices=[], value=None),
            None,
            gr.update(choices=voice_choices(), value=""),
            gr.update(choices=voice_choices(), value=""),
        )

    def _instruct(gender, age, pitch, style):
        return ", ".join(x for x in (gender, age, pitch, style) if x)

    @_friendly
    def on_design_preview(gender, age, pitch, style, text, engine, language):
        instruct = _instruct(gender, age, pitch, style)
        if not instruct:
            raise gr.Error("Choose at least one attribute.")
        backend = studio.backend(engine)
        lang = language or None
        model_text = normalize(text, NormalizeOptions(lang=lang or "ur"), store.load_lexicon()).text
        audio = backend.synthesize(model_text, VoiceRef(instruct=instruct), SynthesisParams(language=lang))
        out = save_audio(tmp_dir / "design_preview.wav", audio, backend.sample_rate)
        return str(out), f"Instruction sent to the model: `{instruct}`"

    @_friendly
    def on_design_save(name, gender, age, pitch, style):
        instruct = _instruct(gender, age, pitch, style)
        if not instruct:
            raise gr.Error("Choose at least one attribute.")
        voice = store.create_voice(name or "", consent=False, instruct=instruct)
        return (
            f"✅ Saved designed voice **{voice['name']}** (`{instruct}`).",
            gr.update(choices=voice_choices(), value=voice["id"]),
            gr.update(choices=voice_choices(), value=voice["id"]),
        )

    # pronunciation ----------------------------------------------------------
    def lexicon_rows():
        return [[w, s] for w, s in store.load_lexicon().items()] or [["", ""]]

    @_friendly
    def on_add_word(word, say):
        store.set_word(word, say)
        return lexicon_rows(), "", ""

    @_friendly
    def on_remove_word(word):
        store.remove_word(word)
        return lexicon_rows(), ""

    @_friendly
    def on_test_text(text, english_mode, number_style):
        result = normalize(text, NormalizeOptions(english_mode=english_mode, number_style=number_style), store.load_lexicon())
        extra = ""
        if result.unknown_english:
            extra = "\n\nKept as English: " + ", ".join(result.unknown_english)
        return result.text + extra

    # history ----------------------------------------------------------------
    def history_rows():
        rows = []
        for p in store.list_projects():
            stats = p.get("stats", {})
            rows.append([p["id"], p.get("title", ""), len(p.get("chunks", [])), stats.get("seconds", ""), p.get("engine", "")])
        return rows or [["", "", "", "", ""]]

    def history_choices():
        return [(f"{p['id']} · {p.get('title', '')[:40]}", p["id"]) for p in store.list_projects()]

    @_friendly
    def on_refresh_history():
        return history_rows(), gr.update(choices=history_choices())

    @_friendly
    def on_pick_history(project_id):
        if not project_id:
            return None, []
        project = store.load_project(project_id)
        files = [str(studio.output_path(project, k)) for k in ("mp3", "wav", "srt") if studio.output_path(project, k)]
        return str(studio.output_path(project, "wav")), files

    @_friendly
    def on_remaster(project_id, preset, out_format):
        if not project_id:
            raise gr.Error("Pick a project.")
        project = studio.render(store.load_project(project_id), preset=preset, output_format=out_format)
        return on_pick_history(project["id"])

    @_friendly
    def on_open_history(project_id):
        if not project_id:
            raise gr.Error("Pick a project.")
        project = store.load_project(project_id)
        return (*project_view(project), project["script"], gr.update(selected="tts"))

    @_friendly
    def on_delete_history(project_id):
        if not project_id:
            raise gr.Error("Pick a project.")
        store.delete_project(project_id)
        return history_rows(), gr.update(choices=history_choices(), value=None), None, []

    # settings -------------------------------------------------------------
    def engine_status():
        lines = ["**Engines installed:** " + ", ".join(f"`{k}` ({v})" for k, v in engines.items())]
        for key in engines:
            if key in studio._backends:
                lines.append("- " + studio._backends[key].status())
        if "omnivoice" not in engines:
            lines.append(
                "\n⚠️ OmniVoice isn't installed here, so only the demo engine is available. "
                "Real voices need a GPU: run the Colab notebook (`notebooks/raaz_voice_studio_colab.ipynb`)."
            )
        lines.append(f"\n**Data folder:** `{store.root}`")
        return "\n".join(lines)

    @_friendly
    def on_load_engine(engine):
        studio.backend(engine).load()
        return engine_status()

    # ---------------------------------------------------------------- layout
    blocks_params = inspect.signature(gr.Blocks.__init__).parameters
    theme = gr.themes.Soft(primary_hue="indigo", neutral_hue="slate")
    style = {"css": CSS, "theme": theme}
    blocks_kwargs = {k: v for k, v in style.items() if k in blocks_params}
    launch_kwargs = {k: v for k, v in style.items() if k not in blocks_params}

    with gr.Blocks(title="Raaz Voice Studio", **blocks_kwargs) as demo:
        project_state = gr.State(None)
        gr.HTML(
            "<div class='raaz-header'><div><h1>Raaz Voice Studio</h1>"
            "<span class='urdu-title'>راز وائس اسٹوڈیو — اردو آواز اور وائس کلوننگ</span></div>"
            f"<span class='tag'>v0.1 · default engine: {engines[default_engine]}</span></div>"
        )
        with gr.Tabs() as tabs:
            # ===================================================== TTS
            with gr.Tab("🎙️ Text to Speech · متن سے آواز", id="tts"):
                with gr.Row(equal_height=False):
                    with gr.Column(scale=3):
                        script = gr.Textbox(
                            label="Script · اسکرپٹ",
                            value=SAMPLE_SCRIPT,
                            lines=12,
                            max_lines=40,
                            rtl=True,
                            elem_classes=["urdu"],
                            placeholder="یہاں اردو متن لکھیں یا پیسٹ کریں...",
                        )
                        counter = gr.HTML(on_count(SAMPLE_SCRIPT))
                        with gr.Row():
                            preview_btn = gr.Button("👁️ Preview text · جانچیں", variant="secondary")
                            generate_btn = gr.Button("🔊 Generate · آواز بنائیں", variant="primary", elem_classes=["generate-btn"])
                        with gr.Accordion("Script markup help · اشارے", open=False):
                            gr.Markdown(MARKUP_HELP)
                        result_audio = gr.Audio(label="Result · نتیجہ", type="filepath", interactive=False)
                        stats_md = gr.Markdown()
                        downloads = gr.File(label="Downloads (audio + subtitles)", file_count="multiple", interactive=False)
                        with gr.Accordion("Sentences · جملے (re-roll or edit one sentence)", open=True):
                            sentences_df = gr.Dataframe(
                                headers=["#", "Sentence", "Sec", "Emotion", "Voice", "Takes"],
                                column_widths=["6%", "50%", "9%", "13%", "13%", "9%"],
                                interactive=False,
                                wrap=True,
                                elem_classes=["urdu-table"],
                            )
                            with gr.Row():
                                sentence_dd = gr.Dropdown(label="Sentence", choices=[], scale=2,
                                                          elem_classes=["urdu-choice"])
                                sentence_audio = gr.Audio(label="This sentence", type="filepath", interactive=False, scale=3)
                            sentence_text = gr.Textbox(label="Edit sentence text", rtl=True, lines=2, elem_classes=["urdu-small"])
                            with gr.Row():
                                reroll_btn = gr.Button("🎲 Re-roll this sentence")
                                edit_btn = gr.Button("✏️ Save text & regenerate")
                        with gr.Accordion("Text preview · متن کی جانچ", open=False) as preview_acc:
                            preview_md = gr.Markdown()
                            preview_df = gr.Dataframe(
                                headers=["#", "Written", "Model reads", "Emotion", "Voice", "Pause ms"],
                                column_widths=["5%", "34%", "34%", "10%", "9%", "8%"],
                                interactive=False,
                                wrap=True,
                                elem_classes=["urdu-table"],
                            )

                    with gr.Column(scale=2, elem_classes=["settings-panel"]):
                        gr.Markdown("### Voice settings · آواز کی سیٹنگز")
                        voice = gr.Dropdown(label="Voice · آواز", choices=voice_choices(), value="",
                                            elem_classes=["bidi-auto"])
                        emotion = gr.Dropdown(label="Emotion · جذبات", choices=EMOTION_CHOICES, value="neutral",
                                              info="Uses the voice's clip for this emotion if you recorded one.")
                        with gr.Row():
                            engine = gr.Dropdown(label="Engine", choices=[(v, k) for k, v in engines.items()], value=default_engine)
                            language = gr.Dropdown(label="Language", choices=LANGUAGE_CHOICES, value="ur")
                        speed = gr.Slider(0.5, 1.5, value=1.0, step=0.05, label="Speed · رفتار")
                        similarity = gr.Slider(1.0, 4.0, value=2.0, step=0.1, label="Similarity / clarity · مشابہت",
                                               info="Guidance scale: higher follows the voice and text more strictly.")
                        variation = gr.Slider(0.0, 1.5, value=0.0, step=0.05, label="Variation · تغیر",
                                              info="Sampling temperature: 0 = most stable; higher = more varied, less predictable.")
                        quality = gr.Slider(8, 64, value=32, step=4, label="Quality steps · معیار",
                                            info="More steps = slower, usually cleaner. 16 is a fast draft.")
                        seed = gr.Number(value=-1, precision=0, label="Seed (-1 = random)",
                                         info="Fix a seed to get the same take again.")
                        with gr.Accordion("Text processing · متن", open=False):
                            english_mode = gr.Radio(
                                [("Write English words in Urdu script", "urdu_script"), ("Keep English as written", "keep")],
                                value="urdu_script", label="English words",
                            )
                            number_style = gr.Radio(
                                [("Colloquial: 1500 → پندرہ سو", "colloquial"), ("Standard: 1500 → ایک ہزار پانچ سو", "standard")],
                                value="colloquial", label="Numbers",
                            )
                            salawat = gr.Radio([("ﷺ → صلی اللہ علیہ وآلہ وسلم", "full"), ("ﷺ → صلی اللہ علیہ وسلم", "short")],
                                               value="full", label="Salawat")
                            strip_aerab = gr.Checkbox(False, label="Remove aerab (zer/zabar/pesh) before reading")
                        with gr.Accordion("Pauses & chunking · وقفے", open=False):
                            comma_ms = gr.Slider(0, 1000, value=150, step=25, label="Pause after comma (ms)")
                            sentence_ms = gr.Slider(0, 2000, value=400, step=25, label="Pause after sentence (ms)")
                            paragraph_ms = gr.Slider(0, 3000, value=800, step=50, label="Pause after paragraph (ms)")
                            max_words = gr.Slider(8, 40, value=22, step=1, label="Max words per chunk")
                        with gr.Accordion("Output · آؤٹ پٹ", open=False):
                            preset = gr.Dropdown(label="Mastering preset", choices=PRESET_CHOICES, value="youtube")
                            out_format = gr.Radio([("WAV", "wav"), ("MP3 + WAV", "mp3")], value="wav", label="Format")
                            room_tone = gr.Checkbox(True, label="Natural room tone in pauses (instead of digital silence)")
                        with gr.Accordion("Advanced (OmniVoice) · ایڈوانسڈ", open=False):
                            t_shift = gr.Slider(0.0, 1.0, value=0.1, step=0.05, label="t_shift (noise schedule)")
                            pos_temp = gr.Slider(0.0, 10.0, value=5.0, step=0.5, label="position_temperature")
                            layer_penalty = gr.Slider(0.0, 10.0, value=5.0, step=0.5, label="layer_penalty_factor")
                            denoise = gr.Checkbox(True, label="denoise")

                setting_inputs = [
                    engine, voice, emotion, language, speed, similarity, variation, quality, seed,
                    english_mode, number_style, salawat, strip_aerab,
                    comma_ms, sentence_ms, paragraph_ms, max_words,
                    preset, out_format, room_tone, t_shift, pos_temp, layer_penalty, denoise,
                ]
                project_outputs = [result_audio, downloads, stats_md, sentences_df, sentence_dd,
                                   project_state, sentence_audio, sentence_text]

                script.change(on_count, script, counter, show_progress="hidden")
                preview_btn.click(on_preview, [script, *setting_inputs], [preview_df, preview_md]).then(
                    lambda: gr.update(open=True), None, preview_acc
                )
                generate_event = generate_btn.click(on_generate, [script, *setting_inputs], project_outputs)
                sentence_dd.input(on_select_sentence, [project_state, sentence_dd], [sentence_audio, sentence_text])
                reroll_btn.click(on_reroll, [project_state, sentence_dd], project_outputs)
                edit_btn.click(on_edit_regen, [project_state, sentence_dd, sentence_text], project_outputs)

            # =================================================== VOICES
            with gr.Tab("🧬 Voices · آوازیں", id="voices"):
                with gr.Row(equal_height=False):
                    with gr.Column():
                        gr.Markdown(
                            "### Clone a voice · آواز کلون کریں\n"
                            "Record or upload **3–10 seconds** of clean speech. Type a **new name** to create a voice, "
                            "or an **existing name** to add another emotion clip to it."
                        )
                        clip_name = gr.Textbox(label="Voice name · نام", placeholder="e.g. میری آواز")
                        clip_desc = gr.Textbox(label="Description (optional)")
                        clip_audio = gr.Audio(label="Reference clip", sources=["upload", "microphone"], type="filepath")
                        clip_emotion = gr.Dropdown(label="This clip's emotion", choices=EMOTION_CHOICES, value="neutral")
                        clip_text = gr.Textbox(label="What is said in the clip (recommended; leave empty for auto)",
                                               rtl=True, lines=2, elem_classes=["urdu-small"])
                        clip_clean = gr.Checkbox(True, label="Clean the clip: trim silence and level it (cut to the best 10 s only if there's no transcript)")
                        clip_consent = gr.Checkbox(False, label=CONSENT_STATEMENT)
                        with gr.Row():
                            check_btn = gr.Button("🔎 Check clip")
                            save_clip_btn = gr.Button("💾 Save voice / add clip", variant="primary")
                        clip_report = gr.Markdown()
                        clip_preview = gr.Audio(label="Clip after cleaning", type="filepath", interactive=False)
                    with gr.Column():
                        gr.Markdown("### Your voices · آپ کی آوازیں")
                        voice_pick = gr.Dropdown(label="Voice", choices=voice_choices(), value="",
                                                 elem_classes=["bidi-auto"])
                        voice_details = gr.Markdown("Pick a voice to see its clips.")
                        voice_clip_dd = gr.Dropdown(label="Clip", choices=[])
                        voice_clip_audio = gr.Audio(label="Clip", type="filepath", interactive=False)
                        with gr.Row():
                            remove_clip_btn = gr.Button("➖ Remove this clip")
                            delete_voice_btn = gr.Button("🗑️ Delete voice", variant="stop")
                        gr.Markdown("---\n### Design a voice (no recording) · آواز ڈیزائن کریں\n"
                                    "OmniVoice's voice design was trained on Chinese and English, so results in Urdu may vary.")
                        with gr.Row():
                            d_gender = gr.Dropdown(["", "male", "female"], value="female", label="Gender")
                            d_age = gr.Dropdown(["", "child", "teenager", "young adult", "middle-aged", "elderly"],
                                                value="young adult", label="Age")
                        with gr.Row():
                            d_pitch = gr.Dropdown(["", "very low pitch", "low pitch", "moderate pitch", "high pitch", "very high pitch"],
                                                  value="moderate pitch", label="Pitch")
                            d_style = gr.Dropdown(["", "whisper"], value="", label="Style")
                        d_text = gr.Textbox(label="Preview text", value="السلام علیکم، یہ میری نئی آواز ہے۔", rtl=True,
                                            elem_classes=["urdu-small"])
                        d_name = gr.Textbox(label="Save as (name)")
                        with gr.Row():
                            d_preview_btn = gr.Button("▶️ Preview design")
                            d_save_btn = gr.Button("💾 Save designed voice")
                        d_audio = gr.Audio(label="Design preview", type="filepath", interactive=False)
                        d_msg = gr.Markdown()

                check_btn.click(on_check_clip, [clip_audio, clip_clean, clip_text], [clip_report, clip_preview])
                save_clip_btn.click(
                    on_save_clip,
                    [clip_name, clip_desc, clip_audio, clip_emotion, clip_text, clip_consent, clip_clean],
                    [clip_report, voice, voice_pick],
                ).then(on_select_voice, voice_pick, [voice_details, voice_clip_dd, voice_clip_audio])
                voice_pick.change(on_select_voice, voice_pick, [voice_details, voice_clip_dd, voice_clip_audio])
                voice_clip_dd.input(on_play_clip, [voice_pick, voice_clip_dd], voice_clip_audio)
                remove_clip_btn.click(on_remove_clip, [voice_pick, voice_clip_dd],
                                      [voice_details, voice_clip_dd, voice_clip_audio, voice, voice_pick])
                delete_voice_btn.click(on_delete_voice, voice_pick,
                                       [voice_details, voice_clip_dd, voice_clip_audio, voice, voice_pick])
                d_preview_btn.click(on_design_preview, [d_gender, d_age, d_pitch, d_style, d_text, engine, language],
                                    [d_audio, d_msg])
                d_save_btn.click(on_design_save, [d_name, d_gender, d_age, d_pitch, d_style], [d_msg, voice, voice_pick])

            # ============================================= PRONUNCIATION
            with gr.Tab("📖 Pronunciation · تلفظ", id="lexicon"):
                gr.Markdown(
                    "Teach the studio how to say names, brands and tricky words. Entries replace whole words before the "
                    "model reads the text. Write the *say as* column the way it should sound, e.g. `Raaz` → `راز`, "
                    "`کل` → `کُل` (with aerab)."
                )
                lex_df = gr.Dataframe(headers=["Word", "Say as"], value=lexicon_rows(), interactive=False,
                                      elem_classes=["urdu-table"])
                with gr.Row():
                    lex_word = gr.Textbox(label="Word")
                    lex_say = gr.Textbox(label="Say as", rtl=True, elem_classes=["urdu-small"])
                with gr.Row():
                    lex_add = gr.Button("➕ Add / update", variant="primary")
                    lex_remove = gr.Button("➖ Remove word")
                gr.Markdown("#### Test the text front-end")
                test_in = gr.Textbox(label="Type any text", rtl=True, elem_classes=["urdu-small"],
                                     value="میٹنگ 3:30 بجے ہے، PTI کی video دیکھیں اور 1,500 روپے بھیجیں۔")
                with gr.Row():
                    test_english = gr.Radio([("Urdu script", "urdu_script"), ("Keep English", "keep")], value="urdu_script",
                                            label="English words")
                    test_numbers = gr.Radio([("Colloquial", "colloquial"), ("Standard", "standard")], value="colloquial",
                                            label="Numbers")
                test_btn = gr.Button("Normalize")
                test_out = gr.Textbox(label="The model will read", rtl=True, elem_classes=["urdu-small"], interactive=False)
                lex_add.click(on_add_word, [lex_word, lex_say], [lex_df, lex_word, lex_say])
                lex_remove.click(on_remove_word, lex_word, [lex_df, lex_word])
                test_btn.click(on_test_text, [test_in, test_english, test_numbers], test_out)

            # =================================================== HISTORY
            with gr.Tab("🕘 History · تاریخ", id="history"):
                with gr.Row():
                    hist_refresh = gr.Button("🔄 Refresh")
                hist_df = gr.Dataframe(headers=["Project", "Title", "Sentences", "Seconds", "Engine"],
                                       value=history_rows(), interactive=False, elem_classes=["urdu-table"])
                hist_pick = gr.Dropdown(label="Project", choices=history_choices(), elem_classes=["urdu-choice"])
                hist_audio = gr.Audio(label="Audio", type="filepath", interactive=False)
                hist_files = gr.File(label="Files", file_count="multiple", interactive=False)
                with gr.Row():
                    hist_preset = gr.Dropdown(label="Re-master with preset", choices=PRESET_CHOICES, value="youtube")
                    hist_format = gr.Radio([("WAV", "wav"), ("MP3 + WAV", "mp3")], value="mp3", label="Format")
                with gr.Row():
                    hist_remaster = gr.Button("🎚️ Re-master")
                    hist_open = gr.Button("📝 Open in editor", variant="primary")
                    hist_delete = gr.Button("🗑️ Delete project", variant="stop")
                hist_refresh.click(on_refresh_history, None, [hist_df, hist_pick])
                hist_pick.input(on_pick_history, hist_pick, [hist_audio, hist_files])
                hist_remaster.click(on_remaster, [hist_pick, hist_preset, hist_format], [hist_audio, hist_files])
                hist_open.click(on_open_history, hist_pick, [*project_outputs, script, tabs])
                hist_delete.click(on_delete_history, hist_pick, [hist_df, hist_pick, hist_audio, hist_files])

            # ================================================== SETTINGS
            with gr.Tab("⚙️ Engine · انجن", id="engine"):
                engine_md = gr.Markdown(engine_status())
                with gr.Row():
                    load_engine = gr.Dropdown(label="Engine", choices=[(v, k) for k, v in engines.items()], value=default_engine)
                    load_btn = gr.Button("⬇️ Load model now")
                gr.Markdown(
                    "**Notes**\n"
                    "- Real voices need a GPU. On a laptop without an NVIDIA GPU, use the Colab notebook and open the "
                    "public link it prints.\n"
                    "- OmniVoice's code is Apache-2.0, but its README says the **model weights are non-commercial "
                    "(CC-BY-NC)**. Fine for personal use; check before selling anything made with it.\n"
                    "- Only clone voices you own or have permission for. Every recorded voice stores your consent confirmation."
                )
                load_btn.click(on_load_engine, load_engine, engine_md)

        generate_event.then(on_refresh_history, None, [hist_df, hist_pick])

    return demo, launch_kwargs


def launch(studio: Studio, default_engine: str = "demo", host: str = "127.0.0.1", port: int = 7860, share: bool = False):
    demo, launch_kwargs = build_app(studio, default_engine)
    demo.queue(default_concurrency_limit=1)
    params = inspect.signature(demo.launch).parameters
    kwargs = {"server_name": host, "server_port": port, "share": share, **launch_kwargs}
    if "allowed_paths" in params:
        kwargs["allowed_paths"] = [str(studio.store.root)]
    demo.launch(**{k: v for k, v in kwargs.items() if k in params})
