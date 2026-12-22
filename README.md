# Raaz Voice Studio · راز وائس اسٹوڈیو

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rehanali1148/raaz-voice-studio/blob/main/notebooks/raaz_voice_studio_colab.ipynb)
[![tests](https://github.com/rehanali1148/raaz-voice-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/rehanali1148/raaz-voice-studio/actions/workflows/tests.yml)
[![License: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue.svg)](LICENSE)

**An open-source studio for Urdu text-to-speech and voice cloning.** Clone a voice from a 3–10 second recording, paste an Urdu script, and get natural-sounding audio with subtitles. It runs free on Google Colab, with no API keys or subscriptions.

> اردو کے لیے ایک اوپن سورس وائس اسٹوڈیو: چند سیکنڈ کی ریکارڈنگ سے اپنی آواز کلون کریں، اردو اسکرپٹ لکھیں، اور سب ٹائٹلز کے ساتھ آڈیو حاصل کریں۔ گوگل کولیب پر مفت چلتا ہے۔

> [!NOTE]
> **Status: v0.1 preview.** The studio and the Urdu text front-end work today, using the stock [OmniVoice](https://github.com/k2-fsa/OmniVoice) model. Stock models still sound non-Pakistani and flat in Urdu; fixing that with a Pakistani-Urdu fine-tune is the next milestone. See the [roadmap](urdu_voice_studio_roadmap.md).

## Why

Most TTS models stumble on real Urdu text. They misread numbers, dates and times, mangle English words inside Urdu sentences, skip honorifics like ﷺ, and sound Indian or Arabic rather than Pakistani. Raaz Voice tackles the text side first with a proper Urdu front-end, wrapped in a studio that feels like the commercial tools.

## Features

**Studio**
- Right-to-left Nastaliq script editor, with a preview of exactly what the model will read
- Voice library: clone from a recording (upload or record in the browser) or design a voice from attributes
- **Emotion clips:** save happy, sad, angry, whisper… recordings of the same voice and switch between them per sentence
- **Dialogue:** lines like `علی: ...` are spoken by your saved voice named *علی*
- Per-sentence **re-roll** and **edit & regenerate**, without redoing the whole script
- Controls for speed, similarity, variation, quality steps and seed, plus advanced model settings
- Exact pauses, natural room tone between sentences, and mastering presets (YouTube −14 LUFS, podcast −16 LUFS, audiobook)
- WAV/MP3 export with **SRT subtitles**, full history, and re-mastering of old projects
- Pronunciation dictionary for names, brands and tricky words
- Reference-clip quality check (length, noise, clipping, level) with plain-language advice

**Urdu text front-end** (`raaz_voice.normalizer`)

| Written | Read as |
| :--- | :--- |
| `2026` · `1947` · `15,00,000` | دو ہزار چھبیس · انیس سو سینتالیس · پندرہ لاکھ |
| `3:30` · `1:30` · `4:45` | ساڑھے تین بجے · ڈیڑھ بجے · پونے پانچ بجے |
| `22/12/2026` | بائیس دسمبر دو ہزار چھبیس |
| `Rs. 1,500` · `15%` · `3.5` | پندرہ سو روپے · پندرہ فیصد · تین اعشاریہ پانچ |
| `0300-1234567` | read digit by digit |
| `ﷺ` · `ؓ` · `ؒ` | صلی اللہ علیہ وآلہ وسلم · رضی اللہ عنہ · رحمۃ اللہ علیہ |
| `mobile` · `PTI` · `NADRA` | موبائل · پی ٹی آئی · نادرا |
| `كيا` (Arabic letters) | کیا |

Aerab (zer, zabar, pesh) you type are kept, so you can force a pronunciation, for example `{کل|کُل}`.

## Quick start

### On Google Colab (free GPU, recommended)

1. Click **Open in Colab** above.
2. Choose **Runtime → Change runtime type → T4 GPU**.
3. Run all cells and open the `gradio.live` link printed at the end.

Voices and history are saved to your Google Drive.

### On your computer

```bash
git clone https://github.com/rehanali1148/raaz-voice-studio.git
cd raaz-voice-studio
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[studio]"
python -m raaz_voice studio          # opens http://127.0.0.1:7860
```

Without an NVIDIA GPU, the studio runs with a **demo engine** that makes placeholder sound, which is useful for trying the interface. For real voices on an NVIDIA GPU, install PyTorch with CUDA, then `pip install omnivoice`, then `python -m raaz_voice studio --engine omnivoice`.

### Command line

```bash
python -m raaz_voice normalize "میٹنگ 3:30 بجے ہے اور قیمت Rs. 1,500 ہے"
python -m raaz_voice generate --text-file script.txt --voice "میری آواز" --out story.mp3
```

## Script markup

| Write | Effect |
| :--- | :--- |
| `[pause 1.5]` · `[وقفہ 1.5]` · `<break time="700ms"/>` | Exact pause |
| `[happy]` `[خوش]` `[sad]` `[اداس]` `[angry]` `[excited]` `[calm]` `[serious]` `[whisper]` | Emotion from here on |
| `علی: آپ کیسے ہیں؟` | Line spoken by the saved voice *علی* |
| `{کل\|کُل}` | Say *کُل*, show *کل* in subtitles |
| Blank line | Paragraph pause |

## Settings and what they control

| Studio setting | OmniVoice parameter | Default |
| :--- | :--- | :--- |
| Speed | `speed` | 1.0 |
| Similarity / clarity | `guidance_scale` | 2.0 |
| Variation | `class_temperature` (0 = most stable) | 0.0 |
| Quality steps | `num_step` | 32 |
| Seed | random seed (fix it to repeat a take) | random |
| Advanced | `t_shift`, `position_temperature`, `layer_penalty_factor`, `denoise` | 0.1, 5.0, 5.0, on |

## Recording a good reference clip

- 3–10 seconds of natural speech in a quiet room, about 15–20 cm from the mic.
- No music, echo or other voices.
- Type what you said in the transcript box; it helps cloning.
- Record extra clips in different emotions and save them under the same voice name.

## Responsible use

Only clone your own voice or a voice you have clear permission to use. The studio asks for, and stores, a consent confirmation for every recorded voice. Don't use this project to impersonate, deceive or defraud anyone. Impersonation and fraud are crimes in Pakistan and elsewhere.

## Licenses

- **This project's code:** [Apache-2.0](LICENSE).
- **OmniVoice model weights:** the OmniVoice README states the weights are **CC-BY-NC (non-commercial)** because of their training data. Personal and research use is fine; check OmniVoice's license before any commercial use.

## Project layout

```text
raaz_voice/
├── normalizer/   Urdu text front-end: numbers, dates, honorifics, English words, chunking
├── audio/        loading, reference-clip checks, stitching, mastering, subtitles
├── backends/     TTS engines behind one interface (OmniVoice, demo)
├── engine.py     script → sentences → speech → mixed, mastered audio
├── storage.py    voices, pronunciation dictionary, history
├── studio/       Gradio web studio
└── cli.py        command line
notebooks/        Colab notebook
tests/            pytest suite
```

## Contributing

Mispronunciation reports are the most useful contribution right now. Open an issue with the text, what you heard, and what it should be. Adding words to the English loanword list (`raaz_voice/normalizer/english.py`) is a great first pull request. Run the tests with:

```bash
pip install -e ".[studio,dev]"
pytest
```
