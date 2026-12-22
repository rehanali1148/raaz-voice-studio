# Open-Source Urdu Voice Studio — Project Roadmap

**Goal:** Build and publish a **100% standalone, API-free, open-source Urdu (+ Urdu-English code-switched) Voice Cloning & TTS Studio** on GitHub and Hugging Face. Zero external APIs, zero subscriptions, fully reproducible by anyone.

> Items marked 🆕 were added in the December 2026 review. Items marked ✏️ correct the original text. The original file is kept as `urdu_voice_studio_roadmap.original.md`.

> [!NOTE]
> 🆕 **Positioning (word this carefully in the README):** Some Urdu cloning attempts already exist: community fine-tunes such as `XTTS-v2-Urdu-FT`, single-speaker models such as Matcha Urdu TTS, Meta's MMS-TTS (non-commercial license), research prototypes, and paid APIs. What does **not** exist yet is a **permissively licensed, local, studio-grade** Urdu voice cloner with a **real Urdu text front-end**. Claim that gap. It is accurate and you can defend it. "No Urdu voice cloner exists" will get picked apart in the comments on launch day.

> [!IMPORTANT]
> **Key Reality Check:** To be 100% independent of APIs *and* truly sound human, you do **not** need to invent a neural network from scratch (that costs \$100k+ in GPUs). You take an **open-weight architecture** (Apache/MIT licensed), build your **own clean Urdu+English data pipeline, Urdu text normalizer, fine-tuned weights, audio post-processor, and Studio UI**, and release everything as an original, complete open-source project.

> [!WARNING]
> 🆕 **License chain rule:** Your released weights can only be as permissive as the *most restrictive* of (a) the base checkpoint and (b) every dataset you trained on. A code license (MIT/Apache) is not a weights license. For example, F5-TTS code is MIT, but its official pretrained checkpoints are **CC-BY-NC-4.0** because they were trained on Emilia. XTTS-v2 weights use the non-commercial Coqui Public Model License, and MMS-TTS is CC-BY-NC-4.0. Settle this in **Phase 0**, before you spend any GPU time.

---

## 🆕 What We're Fixing (Phase 0 Result, December 2026)

Stock OmniVoice, Chatterbox and Microsoft's models were tested on Urdu, and none came close to ElevenLabs. They failed in three ways:

| Problem heard | Root cause | Fix | Where in this plan |
| :--- | :--- | :--- | :--- |
| **Wrong accent** (sounds Indian or Arabic, not Pakistani) | Almost no Pakistani Urdu in their training data | Lots of Pakistani speech, every clip tagged by accent, and final training stages on Pakistani speakers only | Phase 2, Phase 3, Stage 2 |
| **English words in Urdu sentences** | No front-end for mixed Urdu-English text, and no Pakistani code-switched speech in training | Pakistani-style transliteration in the front-end, plus natural code-switched Pakistani speech in the data, so the model learns how Pakistanis actually say English words | Phase 1, Phase 2 |
| **Flat and robotic, no emotion** | Trained on read speech (Common Voice, FLEURS), which is flat by nature; each sentence generated with no context | Expressive conversational data (podcasts, storytelling, talk shows), emotion labels, emotion reference clips per voice, paragraph-level context | Phase 2, Phase 5, Stage 2 |

> [!IMPORTANT]
> All three problems have one root cause: **no large dataset of natural, expressive, Pakistani Urdu speech exists.** Pakistani conversational speech fixes all three at once, because it has the right accent, natural English words, and real emotion. Treat building that dataset as the core of the project. The model is the easier part.

---

## 🆕 Release Plan

Two goals, in this order:

1. **v1.0: the best open-source Urdu voice cloner.** Achievable alone, part-time, in about 5 months.
2. **v2.0: ElevenLabs-level Urdu.** Needs 10–20× more data and a small team (see Stage 2).

After that come the regional languages (see Stage 3).

| Release | What ships | Target |
| :--- | :--- | :--- |
| **v0.1 "Front-end + Studio preview"** | Phase 1 normalizer + basic Studio on the best stock model, clearly labelled as a preview + launch of the voice-donation drive | ~Week 5 |
| **v0.5 "Pakistani accent"** | First fine-tune, focused on fixing the accent + published UrduTTS-Bench scores | ~Week 11 |
| **v1.0 "Best open Urdu cloner"** | 100–200 h fine-tune including Pakistani conversational speech, natural English words, emotion through reference clips, watermarking, HF Space, Urdu docs | ~Week 20 |
| **v2.0 "ElevenLabs-level Urdu"** | 500–2,000 h of expressive Pakistani speech, an LLM-based TTS model, emotion tags | ~12–18 months |
| **v3.x "Regional languages"** | Punjabi (Shahmukhi), Sindhi, Saraiki, each fine-tuned from the Urdu model | Starts after v1.0 |

Because stock models failed the Phase 0 test, v0.1's value is the normalizer, the Studio and the start of data collection, not voice quality. Mispronunciation reports from v0.1 users become your lexicon entries and test cases for v0.5. The week numbers assume you are working alone and part-time (~15–20 h/week). The original 7-week plan was too optimistic: the data pipeline and training runs alone usually take longer than that.

---

## 🆕 Fast Track: Kaggle + Colab (Google AI Plus)

The week estimates above assume one person writing all the code alone. With an AI coding assistant writing most of the code, the code takes days. What actually sets the pace is **GPU quota** and **data**.

**Available compute** (approximate; check your own accounts):

| Resource | What you get | Best use |
| :--- | :--- | :--- |
| **Kaggle (free)** | ~30 GPU-hours/week (2× T4 or 1× P100), sessions up to ~12 h, runs in the background after "Save & Run All" | **Main training runs.** Use both T4s at once (multi-GPU with `accelerate`) in fp16; T4s don't support bf16. If a full fine-tune doesn't fit in a T4's 16 GB, use LoRA or 8-bit Adam. |
| **Colab via Google AI Plus** | Reportedly ~50 compute units/month: roughly 25–30 T4-hours or 3–4 A100-hours (Colab shows the exact rate per GPU) | **Evaluating checkpoints, quick experiments, the Studio demo, Whisper transcript checks.** Sessions stop when you close the tab, so keep jobs short. |
| **Kaggle/Colab CPU sessions** | Don't use GPU quota | Audio conversion, VAD, filtering, building manifests. |
| **Your own PC** | — | Recording, normalizer development, listening to samples. |

**Running both at the same time:** yes, but on *different jobs*, not one model split across both. Kaggle and Colab GPUs sit in different data centres. A single model training across both would have to sync over the internet after every step, which is slower than using one GPU alone. Instead:

- Kaggle trains while Colab evaluates each new checkpoint and runs UrduTTS-Bench.
- Or each runs its own experiment (e.g., two learning rates) and you keep the better one.
- Both read data from, and save checkpoints to, a private Hugging Face repo, so either machine can pick up where the other stopped.
- Don't open extra Kaggle accounts for more quota. Kaggle allows one account per person and bans multi-accounting.

**Sprint plan (first personal model to test in ~2 weeks):**

| When | You | Code (written with your AI assistant) | GPU |
| :--- | :--- | :--- | :--- |
| Day 1 | Record 30–60 min of your own voice: a script, spontaneous speech, and several emotions | Urdu normalizer + tests; the recording script | — |
| Days 2–3 | Download datasets; accept the IndicVoices-R terms | Data pipeline; Kaggle training notebook with auto-resume | Kaggle CPU: cleaning · Colab: Whisper checks |
| Days 3–7 | Listen to samples and note problems | Basic Studio (Gradio) | Kaggle: stage 1 (general Urdu) · Colab: evaluate checkpoints |
| Days 8–14 | Record more if needed | Studio features, emotion reference clips | Kaggle: stage 2 (Pakistani data + your voice) · Colab: benchmark |

After ~2 weeks you should have a **personal model** to test: Urdu in your own voice with your Pakistani accent. It may need more rounds before it sounds right. A model that clones *any* voice with a Pakistani accent needs much more Pakistani data from many speakers, so keep collecting it in the background (Phase 2).

> [!TIP]
> If speed matters more than \$0: one day on a rented RTX 4090 (≈ \$10–15) does roughly as much training as 2+ weeks of Kaggle quota (rough estimate).

---

## Architecture Overview

```mermaid
flowchart LR
    A["Raw Input<br/>(Urdu script / English / Numbers<br/>/ Roman Urdu later)"] --> B["Urdu Text Normalizer<br/>(Unicode, Numbers, Dates,<br/>Honorifics, Loanwords, Aerab)"]
    L["Pronunciation Lexicon<br/>(built-in + user overrides)"] --> B
    B --> C["Sentence Chunker<br/>(Smart Pause Splitting)"]
    D["User Voice Sample<br/>(6-15s Audio + Optional Transcript)"] --> Q["Reference Quality Check<br/>(SNR, Music, Clipping, Length)"]
    Q --> E["Reference Audio Cleaner<br/>(Trim, Mild Denoise, 24kHz Mono)"]
    E --> R["Urdu ASR<br/>(Auto-transcript if missing)"]
    C --> F["Fine-Tuned Open-Weight<br/>Urdu TTS / Cloning Engine<br/>(behind a TTSBackend interface)"]
    E --> F
    R --> F
    F --> G["Audio Post-Processor<br/>(Warm EQ, Compression,<br/>Loudness, Stitching)"]
    G --> W["Watermark<br/>(AudioSeal)"]
    W --> H["Final WAV / MP3 + SRT<br/>(Web UI, CLI & Local API)"]
```

---

## 🆕 Phase 0 — Groundwork & Baselines *(Week 1, a few days, \$0)*

- [x] **Test what already exists, hands-on.** ✅ *Done, December 2026:* stock OmniVoice, Chatterbox and Microsoft's models all failed on accent, English words and emotion (see "What We're Fixing"). Still worth a quick test so your benchmark has every baseline: `XTTS-v2-Urdu-FT`, Matcha Urdu TTS and MMS-TTS `urd`, with the same 10 sentences and the same reference voice.
- [x] ✅ *Checked December 2026: OmniVoice's README says its weights are CC-BY-NC (non-commercial). Fine for a personal and open-source studio; a commercial product would need a different base model.* **Verify the OmniVoice license end to end.** The Hugging Face card says Apache-2.0. Also read the `LICENSE` files in the GitHub repo, including the audio tokenizer's license and any notes on training data. At least one third-party mirror claims the weights are CC-BY-NC. If the license turns out not to be clean, choose your fallback now.
- [ ] **Pick your accent target**, for example standard Pakistani Urdu as a Karachi or Lahore newsreader speaks it. This decides which data you give more weight later.
- [ ] **Record your own gold data early** (30–60 min, using the recording guide in Phase 2). It becomes your reference voice for benchmarking from day one.
- [ ] **Start UrduTTS-Bench** (see the Evaluation section). Your original 10 sentences are the first entries.

---

## Phase 1 — Repo Foundation & Urdu Text Front-End *(Weeks 1–3, \$0)*

The **#1 unique value** almost no Urdu TTS repo has is a proper Urdu text front-end. Even before training a single checkpoint, this solves most robotic glitches.

- [ ] **Create public GitHub repo** (suggested name: `urdu-voice-studio` or `awaaz-studio` — check name availability).
- [ ] **License & structure:** Choose **Apache-2.0** or **MIT** license (note: verify the license of whichever base model weights you fine-tune!).
  - 🆕 Use `pyproject.toml` (managed with `uv`), `ruff` + `pre-commit`, and pinned dependencies. See the suggested repo layout at the end of this file.
- [ ] **Build `urdu_normalizer/` Python module** (with unit tests):
  - 🆕 **Language-aware from day one,** because Punjabi, Sindhi and Saraiki come later. Every function takes a `lang` parameter (`ur` now; Shahmukhi Punjabi, Sindhi and Saraiki later), and the package name shouldn't lock you into Urdu. Rules that are right for Urdu are wrong for other languages: Urdu maps Arabic `ك` to `ک`, but Sindhi's standard k is `ڪ`, and the implosive letters of Sindhi and Saraiki (such as `ٻ ڄ ڳ`) must never be "corrected" into Urdu letters.
  - Normalize Unicode variants (Arabic `ك` / `ي` → Urdu `ک` / `ی`, remove stray invisible characters).
    - 🆕 Also map `ى` → `ی`, Arabic `ه` → `ہ`, and `ة` → `ۃ`. Fix `ھ`/`ہ` confusion (`ھ` is only for aspiration, as in `بھ`). Handle precomposed `ۂ` and `ۓ`. Convert both digit sets (Urdu `۰–۹` and Arabic-Indic `٠–٩`) to Western digits before number expansion.
    - 🆕 Handle **ZWNJ (U+200C)** deliberately. It marks word-internal boundaries in compounds, so use it for word splitting first and remove it afterwards.
  - Convert digits/numbers to spoken Urdu words (e.g., `2026` → `دو ہزار چھبیس`, `15%` → `پندرہ فیصد`).
    - 🆕 Numbers 1–99 need a **full lookup table**, because Urdu number words are irregular (`47` = `سینتالیس`, `49` = `انچاس`, `99` = `ننانوے`). Above that, use `سو / ہزار / لاکھ / کروڑ / ارب`. That is South Asian grouping, not million/billion.
    - 🆕 Years are read differently from amounts: `1947` → `انیس سو سینتالیس`, not `ایک ہزار نو سو سینتالیس`.
    - 🆕 Offer the colloquial hundreds reading as an option: `1500 روپے` → `پندرہ سو روپے`.
    - 🆕 Decimals: `3.5` → `تین اعشاریہ پانچ`. Ordinals: `پہلا، دوسرا، تیسرا، چوتھا`, then `-واں`.
    - 🆕 Times use Urdu fraction words: `1:30` → `ڈیڑھ بجے`, `2:30` → `ڈھائی بجے`, `3:30` → `ساڑھے تین بجے`, `2:15` → `سوا دو بجے`, `4:45` → `پونے پانچ بجے`.
    - 🆕 Dates are DD/MM in Pakistan (`22/12/2026`). Support Gregorian and Islamic month names, currency (`Rs.`, `₨`, `روپے`), and read phone and CNIC numbers **digit by digit**.
  - Handle Urdu punctuation (`،`, `۔`, `؟`, `!`) and insert clean pause markers.
  - 🆕 **Religious honorifics.** A large share of Urdu content is religious, and almost no TTS handles these:
    - `ﷺ` (U+FDFA) and `ؐ` (U+0610) → `صلی اللہ علیہ وآلہ وسلم` or `صلی اللہ علیہ وسلم`. Make the variant configurable, because usage differs between communities.
    - `ؑ` (U+0611) → `علیہ السلام`
    - `ؒ` (U+0612) → `رحمۃ اللہ علیہ`
    - `ؓ` (U+0613) → `رضی اللہ عنہ`
    - Also expand text abbreviations such as `رح` and `رض` when they stand alone after a name.
  - 🆕 **Acronyms:** spell out short all-caps tokens (`PTI` → `پی ٹی آئی`, `AI` → `اے آئی`), unless the lexicon says the acronym is read as a word (`NADRA` → `نادرا`, `WAPDA` → `واپڈا`).
  - **English Loanword Resolver:** Dictionary + rule-based transliterator turning common English terms (`video`, `mobile`, `online`, `subscribe`, `download`, `AI`, `software`) into natural Urdu phonetic script (`ویڈیو`, `موبائل`, `آن لائن`, `سبسکرائب`, etc.).
    - 🆕 A dictionary alone can't cover every English word. Use a fallback chain: your curated dictionary → **CMUdict** lookup → **g2p_en** for unknown words → an ARPAbet-to-Urdu-script mapping table. Map English /t/ and /d/ to the retroflex `ٹ` and `ڈ`, which is how Urdu already spells `ڈاکٹر` and `ٹیلی فون`. Check the CMUdict and g2p_en licenses; both are permissive as far as I know.
    - 🆕 Target **Pakistani English**, not American English: /θ/ as in *think* → `تھ`, /ð/ as in *this* → `د`, /v/ and /w/ both → `و`, /t d/ → `ٹ ڈ`, and always pronounce the r. Let users change individual words in the lexicon.
  - 🆕 **Diacritics (aerab), heteronyms and izafat: the hardest problem in Urdu TTS.** Urdu is written without short vowels, so one spelling can have several readings:
    - `کل` = *kal* (yesterday/tomorrow) or *kul* (total)
    - `بنا` = *banā* (made) or *binā* (without)
    - `سر` = *sar* (head) or *sur* (musical note)
    - Izafat and waw-e-atf usually go unwritten: `وزیر اعظم` → *wazīr-e-āzam*, `حکومت پاکستان` → *hukūmat-e-Pakistan*, `آب و ہوا` → *āb-o-hawā*.
    - **Decision:** never strip aerab that the user typed, so users can force a pronunciation. In Phase 3, train with random diacritic dropout so the model works both with and without aerab.
    - Add a `heteronyms.csv` and izafat rules for the most common cases. A neural diacritizer can wait for v2.
  - 🆕 **Pronunciation lexicon** (`lexicons/*.csv`): built-in entries plus user overrides loaded at runtime, for names, brands, and places such as `مظفرگڑھ`. This is also the easiest way for people who don't code to contribute.
  - 🆕 **Word spacing:** Urdu text often has missing or extra spaces (`خوبصورت` vs `خوب صورت`). Normalize spacing before looking words up in the lexicon.
  - 🆕 **Roman Urdu input** *(stretch goal for v1.x)*: a lot of Pakistani text is typed in Latin script, like `aap kaise hain`. Detect Roman Urdu versus English and transliterate it to Urdu script. Google's Dakshina dataset includes Urdu romanizations; check its license. This is very valuable to users but hard, so don't hold v0.1 back for it.
  - **Smart Sentence Chunker:** Splits long scripts into natural 8–18 word breath chunks so TTS never drifts or loses prosody.
    - 🆕 Never split inside a number, a date, an izafat phrase, or a quote. Handle long social-media text that has no `۔` at all, and keep every chunk under the model's maximum text length.
  - 🆕 **Explain mode:** return a diff of every change the normalizer made. The Studio's "preview normalized text" view uses it.
- [ ] **Add unit tests (`pytest`) + GitHub Actions CI** so your repo immediately looks like a serious engineering project.
  - 🆕 Use **golden-file tests**: 200+ `input → expected output` pairs in a TSV file, so every bug report can become a test case.

**Milestone 1 Deliverable:** A working, tested `pip`-installable Urdu text normalization package on GitHub.

---

## Phase 2 — Clean, Permissive Urdu Speech Dataset Pipeline *(Weeks 3–8, then ongoing, \$0)*

Quality of data > everything else. Existing Urdu clones sound robotic mainly because they were trained on **2–5 hours of noisy, flat data** and have **no Urdu text front-end**.

- [ ] **Use only legally usable, open datasets** (so anyone can reproduce your training and you never get DMCA/license issues):

| Dataset | License | Notes |
| :--- | :--- | :--- |
| **Mozilla Common Voice (Urdu)** | CC0 | Many speakers recorded on phone and laptop mics, with few clips each. Good for variety, weak on audio quality. The download terms forbid trying to identify speakers. |
| **Google FLEURS (Urdu)** | CC-BY-4.0 | Clean read speech, but only a few hours, and it is **16 kHz** audio. |
| 🆕 **AI4Bharat IndicVoices-R (Urdu)** | CC-BY-4.0 | **~78.6 h from 460 speakers**, already restored to TTS quality. You must accept terms to download it. ⚠️ The speakers are mostly **Indian**, which pushes the model toward exactly the accent problem you heard. Use it only in early training stages, to teach the model Urdu, and never in the final stage. |
| **OpenSLR / Hugging Face permissive Urdu corpora** | varies | Verify each dataset's license before mixing. |
| **Your own recorded Urdu + English speech** | yours | 30–60 min of clean conversational Pakistani Urdu. Your *gold standard* for testing and benchmarking. |
| 🆕 **Community data drive** | CC0 or CC-BY, with signed consent | Volunteers from Karachi, Lahore, Islamabad, Peshawar and elsewhere. Prioritize female voices and a range of ages. |
| 🆕 **Creative Commons Pakistani YouTube** | CC-BY (check each video) | Podcasts, talks and storytelling in natural Pakistani Urdu with English mixed in: the best single fix for all three problems. YouTube lets creators mark videos as CC-BY. Existing CC-BY YouTube corpora such as YODAS may already include some Urdu; check how much, and its accent. |
| 🆕 **Licensed partner audio** | Written agreement | Pakistani podcasters, audiobook publishers, FM radio and story channels. Offer credit, a free custom voice or a revenue share in return. |
| 🆕 **Paid voice actors** | Work-for-hire contract | The same script recorded in several emotions (neutral, happy, sad, angry, excited, whispering). The cleanest way to teach emotion. |

- [ ] **Build `data_pipeline/` automated cleaning scripts:**
  1. Convert all audio to **24 kHz mono WAV**.
     - 🆕 **Sample-rate trap:** check each clip's *real* bandwidth from its spectral roll-off, not from the file header. Audio upsampled from 16 kHz (FLEURS, for example) teaches the model to sound muffled. Tag every clip with its bandwidth, and use only full-band clips in the final fine-tuning stage.
  2. **VAD (Voice Activity Detection)** trimming to remove long dead silence.
  3. **SNR / noise filtering** (drop clips with heavy hum, echo, or clipping). 🆕 Also detect reverb, background music, and clips with more than one speaker.
  4. **Duration filtering** (keep 2–12 second utterances; drop junk fragments).
  5. **Transcript verification** with open-source **Whisper** (compute Character Error Rate / Word Error Rate and discard mismatched clips).
     - 🆕 Force `language="ur"`. Otherwise Whisper sometimes answers in Hindi script or translates.
     - 🆕 Run **your own normalizer on both** the dataset transcript and Whisper's output before computing CER, so numbers and spelling variants don't count as errors.
     - 🆕 Tune the rejection threshold on ~200 clips you have checked by hand. Also try the Urdu fine-tuned Whisper checkpoints on Hugging Face.
  6. 🆕 **Forced alignment** (e.g., `ctc-forced-aligner`) to split long recordings and trim them precisely. You need this for your own recordings and for any audiobook-style data. Check the aligner model's license; many MMS-based aligners are CC-BY-NC.
  7. Output a clean Hugging Face-style metadata manifest (`audio_path | transcript | speaker_id | duration`).
     - 🆕 Add `gender`, `source`, `license`, `bandwidth` and `snr` columns, and also export the JSONL format that OmniVoice's training scripts read.
  8. 🆕 **Split train/val/test by speaker.** Hold out whole speakers, so you can test zero-shot cloning on voices the model has never heard.
  9. 🆕 **Accent tagging:** label a few hundred clips as Pakistani or Indian Urdu by ear, train a small classifier on speaker embeddings, and use it to filter and weight all the data. This targets the accent problem directly.
  10. 🆕 **Emotion and style tagging:** label clips with emotion (a speech-emotion model plus a manual check) and with non-verbal sounds such as laughs, sighs and breaths. Stage 2's emotion tags are learned from these labels.
  11. 🆕 **One convention for English words in transcripts:** either Latin script or Urdu script, applied everywhere. Whisper is inconsistent on mixed speech, so normalize its output to your convention.
- [ ] 🆕 **In-the-wild pipeline** for podcasts and YouTube: separate out music and background noise (e.g., Demucs), split speakers (diarization, e.g., pyannote), run VAD and Urdu ASR, then score quality (e.g., DNSMOS). Emilia-Pipe is an open reference implementation of this whole chain. Check each tool's license.
- [ ] 🆕 **Recording guide** for your own and community recordings:
  - Record in a small, quiet room with soft furnishings, always with the same mic, at 44.1 or 48 kHz, 15–20 cm from the mic.
  - Use a script that covers aspirates (`بھ پھ تھ ٹھ جھ چھ دھ ڈھ کھ گھ`), retroflexes (`ٹ ڈ ڑ`), `ں`, `ق خ غ`, numbers, English words, questions, and emotional lines.
  - 🆕 Include **spontaneous speech**, not only reading. Prompts such as "tell a story from your childhood", "explain your favourite recipe" or "argue with a friend about cricket" give natural rhythm and emotion. Read sentences produce flat voices.
- [ ] 🆕 **Publish scripts and manifests, not copies of the audio,** unless both the license and the dataset's terms allow redistribution. IndicVoices-R, for example, is gated behind accepted terms.
- [ ] **Target dataset sizes:**
  - **Prototype:** 5–10 hours of the cleanest audio (verify training works end-to-end).
  - ✏️ **v1.0 Release:** 100–200 hours of clean, multi-speaker Urdu, with as much Pakistani conversational, code-switched speech as you can get.
  - 🆕 **v2.0 (Stage 2):** 500–2,000 hours, at least half of it conversational or expressive.

**Milestone 2 Deliverable:** Automated, reproducible dataset-building scripts + dataset card documenting exact sources, hours, and licenses. 🆕 The card should break hours down by source, gender, and accent. Include a `NOTICE` file with dataset attributions, which CC-BY requires.

---

## Phase 3 — Base Model Selection & Fine-Tuning *(Weeks 6–18, \$0–\$100)*

Pick **one** permissive open-weight backbone to avoid splitting effort:

| Backbone | License | Strengths | Trade-off |
| :--- | :--- | :--- | :--- |
| **OmniVoice (`k2-fsa/OmniVoice`)** | ✏️ Code **Apache-2.0**, but its README says the **weights are CC-BY-NC** (training data includes Emilia), even though the HF card is tagged Apache-2.0. Fine-tunes inherit the non-commercial limit. | 600+ languages, 0.6B params, diffusion language model. Documented fine-tuning (JSONL manifest + `init_from_checkpoint`). Community fine-tunes for other low-resource languages already exist (e.g., Yoruba). | Newer, with a smaller fine-tuning community than F5-TTS |
| **F5-TTS** | ✏️ Code is MIT, but the **official checkpoints are CC-BY-NC-4.0** | Very mature fine-tuning scripts; strong voice-cloning naturalness | Anything fine-tuned from the official weights is non-commercial. A permissive F5 model would mean training from scratch, which is beyond this budget. |

> [!TIP]
> 🆕 **Recommendation: start with OmniVoice.** If Urdu is already in its pretraining data, your fine-tune is **accent and quality adaptation**, not teaching it a new language. That needs far less data and GPU time. Keep F5-TTS only as a fallback for a non-commercial research track.
>
> 🆕 **After the Phase 0 test:** stock OmniVoice's Urdu isn't good enough, so the fine-tune has to do real work. Expect to need the 100–200 h planned for v1.0, not the 5–10 h prototype, before it sounds right. For ElevenLabs-level quality, Stage 2 moves to an LLM-based model.

🆕 **Use these as baselines only, not as a base to build on:** XTTS-v2 has a non-commercial license (CPML) and no official Urdu support. The community `XTTS-v2-Urdu-FT` model is tagged MIT, but it is derived from CPML weights, so treat that tag with caution. MMS-TTS `urd` is CC-BY-NC and can't clone voices.

- [ ] 🆕 **Put every model behind a `TTSBackend` interface**, e.g., `synthesize(text, ref_audio, ref_text, **opts)`, so the Studio never depends on one model. Switching backbones or adding a CPU model then becomes a plugin, and a license surprise doesn't kill the project.
- [ ] **Build `training/` folder:**
  - Reproducible config files (YAML/JSON).
  - Single-command training & checkpoint-resuming script (works on **free Kaggle T4/P100** for small runs and **RunPod/Vast.ai RTX 4090/A100** if you later scale up).
    - 🆕 Save a checkpoint every ~30 minutes and resume automatically. Kaggle gives roughly 30 GPU-hours a week, in sessions of up to about 12 hours (check the current limits). Push checkpoints to a private Hugging Face repo.
  - 🆕 Keep ~10–20% English and code-switched data in every training stage, so the model doesn't forget how to say English words (catastrophic forgetting).
  - 🆕 Apply random diacritic dropout (see Phase 1).
  - 🆕 Try LoRA or partial fine-tuning first. It is cheaper and forgets less. Do a full fine-tune only if that isn't enough.
  - 🆕 Log training to TensorBoard (or the W&B free tier).
  - 🆕 **Train in stages:** (1) all usable Urdu, including IndicVoices-R, to learn the language; (2) Pakistani speech only, to fix the accent; (3) your best expressive, full-band Pakistani data, for the final polish.
  - 🆕 **Context for natural flow:** experiment with feeding the previous sentence (its text and generated audio) as context when generating the next one, so intonation carries across sentences instead of resetting each time.
  - Automatic evaluation samples generated every `N` steps on a fixed **10-sentence Urdu + English benchmark set** (so you can *hear* real progress). 🆕 Also compute the automatic metrics from the Evaluation section on UrduTTS-Bench.
- [ ] ✏️ **Run a prototype fine-tune** on 5–10 hours (free GPU). It only proves the pipeline works end to end; the first real model is v0.5.
- [ ] ✏️ **Compare objectively against stock OmniVoice, `XTTS-v2-Urdu-FT` and MMS-TTS** on the exact same sentences and the same reference voice. Stock XTTS-v2 has no official Urdu support, so beating it proves nothing.
- [ ] ✏️ **Scale to v1.0** on 100–200 hours once the v0.1 pipeline is proven.
- [ ] 🆕 **Final polish stage:** a short fine-tune on only your best full-band, Pakistani-accent data.
- [ ] 🆕 **CPU export:** test ONNX export and quantization. Check whether `sherpa-onnx`, from the same k2-fsa team, supports the model on CPU and Android.
- [ ] **Publish model weights** to **Hugging Face Hub** (with a clear Model Card).
  - 🆕 Publish in `safetensors` format.
  - 🆕 The model card should cover: the license chain, data sources and hours, benchmark scores, known limitations (accent, heteronyms), intended use, and a misuse policy.

**Milestone 3 Deliverable:** Your own fine-tuned Urdu model weights hosted publicly on Hugging Face + training recipes on GitHub.

---

## Phase 4 — Audio Post-Processing Engine *(v0.1 basics: Weeks 4–5 · full: by Week 18, \$0)*

Raw AI output almost always sounds "too dry and clean," which tips listeners off subconsciously.

🆕 *v0.1 scope:* reference trimming, loudness normalization, and chunk stitching. Everything else can come later.

- [ ] **Build `audio_polish/` module** (pure local Python using `scipy`/`pydub`/`soundfile`/`ffmpeg`, zero cloud):
  - Reference audio preprocessor (auto-trim silence, optional noise reduction, normalize loudness so any user mic works cleanly).
    - 🆕 Heavy noise reduction *hurts* cloning, because the model copies the artifacts. Use a mild neural denoiser such as **DeepFilterNet** (MIT/Apache-2.0), and let users compare the raw and cleaned reference.
  - 🆕 **Reference quality checker:** score the user's clip on length, SNR, clipping, reverb, music, and extra speakers, and explain problems in plain Urdu or English (e.g., "آواز میں بیک گراؤنڈ میوزک ہے"). This is the biggest single UX win for cloning quality.
  - 🆕 **Auto-transcribe the reference** with Urdu ASR when the user doesn't provide a transcript. A wrong reference transcript is one of the most common causes of artifacts, so show the transcript and let the user edit it.
  - Output mastering chain: gentle warm EQ, soft compression, de-essing, loudness normalization.
    - ✏️ Loudness targets: **YouTube ≈ −14 LUFS**, **podcasts ≈ −16 LUFS**, true peak at or below −1 dBTP. Use `pyloudnorm`.
  - Natural pause stitching between generated chunks (subtle 150–300 ms breaths instead of robotic hard cuts).
    - 🆕 Keep chunks consistent with each other: use the same reference and a fixed seed per project, loudness-match every chunk, apply 10–30 ms crossfades, and flag chunks whose pitch or speed drifts from the rest.
  - Export presets: **YouTube Voiceover**, **Podcast/Storytelling**, **Raw Studio**.
  - 🆕 **Invisible watermark** with **AudioSeal** (by Meta; MIT license, including the weights, since April 2024). Make it the last step after mastering and turn it on by default. Ship a `urdu-voice detect file.wav` command too.
    - AudioSeal works at 16 kHz. Compute the watermark at 16 kHz, upsample it, and add it to your 24 kHz output.
    - Test that detection still works after MP3 export.

**Milestone 4 Deliverable:** Noticeably warmer, more human output even from identical model generations.

---

## Phase 5 — "Studio" UI, CLI & Local API *(v0.1 basics: Weeks 4–5 · full: Weeks 14–19, \$0)*

Give users the **ElevenLabs-like experience** — 100% locally or in 1-click Google Colab, with zero API keys.

🆕 *v0.1 scope:* paste text, preview the normalized text, pick a voice, generate, and download. The CLI comes in the same release.

- [ ] **Clean Web UI (Gradio or FastAPI + lightweight web UI):**
  - Save reusable **Voice Profiles** (upload once, name it, reuse forever locally).
  - Paste long Urdu scripts → auto-normalize → preview normalized text → generate in chunks → stitch automatically.
  - Per-sentence **Re-roll** button (if one sentence sounds off, regenerate *only* that sentence, just like a real studio!).
  - Simple controls: Speed, Expressiveness, Pause length, Output preset.
  - 🆕 **Emotion reference clips:** a voice profile can hold several clips of the same voice (neutral, happy, sad, angry, excited, whispering). The user picks an emotion per sentence, and the matching clip becomes the reference. Cloning copies the reference clip's emotion, so this gives real emotion control even before Stage 2.
  - Download `.wav` / `.mp3` + full project history.
  - 🆕 **RTL and Nastaliq:** set `dir="rtl"`, use the **Noto Nastaliq Urdu** font (OFL license), and add extra line height, because Nastaliq is tall. Test Gradio textboxes early; they don't handle RTL well out of the box.
  - 🆕 **Urdu interface option**, not just English labels.
  - 🆕 **Pronunciation editor:** the user clicks a word and types a respelling or adds aerab. The fix is saved to the user lexicon and applied everywhere.
  - 🆕 **Simple inline markup:** `[وقفہ 0.5]` or `[pause 0.5s]` for pauses, and `{word|respelling}` for one-off pronunciations.
  - 🆕 **SRT/VTT subtitle export**, using the chunk timings. YouTube creators will love this.
  - 🆕 **Dialogue mode:** lines such as `علی: ...` and `سارہ: ...` are each mapped to a voice profile. Useful for stories, podcasts and children's content.
  - 🆕 **Consent checkbox** when a user creates a voice profile. Store the attestation in the profile's metadata.
  - 🆕 **Project files** that save the text, voice, settings and seeds, so a project re-renders identically later.
- [ ] **CLI tool** (`urdu-voice generate --voice me.wav --text "script.txt" --out out.wav`).
- [ ] **Optional local REST API** (FastAPI) so developers can plug it into their own apps offline.
  - 🆕 Make it **OpenAI-compatible** (`POST /v1/audio/speech`) so it works directly with existing tools such as Open WebUI and n8n.
  - 🆕 A Home Assistant (Wyoming) adapter would be a nice bonus. Home Assistant users are already asking for local Urdu TTS.
- [ ] **One-Click Google Colab Notebook** badge in the README so users without a GPU can run it free in 2 clicks.
- [ ] 🆕 **Install for Windows first.** Most of your target users have Windows laptops.
  - Ship a portable zip or an `install.bat`, plus a Pinokio script.
  - Detect a GPU automatically.
  - Offer a **CPU mode** with honest speed numbers (e.g., "≈ X seconds per sentence on a Core i5 with 8 GB RAM").
- [ ] 🆕 **Offline first:** models download once into a configurable cache folder, and after that everything runs offline.

**Milestone 5 Deliverable:** Polished, genuinely useful desktop/web tool anyone can run with zero coding or paid APIs.

---

## Phase 6 — Public Launch & Open-Source Polish *(soft launch with v0.1 at ~Week 5 · full launch ~Week 20, \$0)*

What makes a public GitHub repo stand out (for real users, stars, and open-source developer program applications):

- [ ] **Standout `README.md`:**
  - Clear problem statement (*"Why Urdu voice cloning sounds robotic—and how we fixed it"*).
  - **Before vs. After audio samples** (same voice, stock model vs. your tool).
  - One-click **Open in Colab** badge + local install in 3 commands.
  - Clear architecture diagram & dataset/license transparency.
  - Ethics & consent notice (clone only your own voice or with explicit permission). 🆕 Expanded in the Ethics section below.
  - 🆕 An **Urdu README (`README_ur.md`)** and a short demo video in Urdu.
- [ ] **Quality signals:**
  - Clean commit history (no single giant dump—commit step by step as you build!).
  - `pytest` unit tests passing in GitHub Actions.
  - Semantic version tags (`v0.1.0`, `v1.0.0`) + GitHub Releases.
  - `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and issue templates.
  - 🆕 A **"Mispronunciation report" issue template** asking for the text, what the user heard, and what it should be, with optional audio. Each report becomes a lexicon entry and a golden test.
  - 🆕 `good first issue`s for people who don't code, such as "add 20 words to the loanword lexicon".
- [ ] **Demo Hugging Face Space**
  - ✏️ ZeroGPU hosting on personal accounts has required HF PRO (≈ \$9/month). Current docs mention a small allowance for free accounts in good standing, so check the rules before launch. Free CPU Spaces will be slow.
  - 🆕 Demo safeguards: watermark on, rate limits, and either preset voices from people who consented, or uploads that must include a short spoken consent phrase.
- [ ] **Share publicly:** Reddit (`r/LocalLLaMA`, `r/Pakistan`, `r/Urdu`, `r/MachineLearning`), LinkedIn, X/Twitter, and Hugging Face community.
  - 🆕 Also go where your users actually are: Urdu YouTube creator communities, Facebook groups, and university CS societies (FAST, NUST, LUMS, ITU, UET).
  - 🆕 Reach out to Urdu NLP researchers, such as CLE at UET Lahore, as possible collaborators and data partners.

---

## 🆕 Evaluation & UrduTTS-Bench

Ten sentences let you *hear* progress, but they can't *prove* it. Grow the benchmark to ~150–200 sentences and publish it as a Hugging Face dataset. A public Urdu TTS benchmark is a contribution in its own right.

| Category | What to include |
| :--- | :--- |
| Numbers, dates, times, currency | `1947`, `15%`, `3:30`, `Rs. 1,500`, `22/12/2026`, a CNIC number |
| Code-switching | `میرا mobile hang ہو گیا ہے`, `آج کی video میں...` |
| Heteronyms, izafat, waw-e-atf | `کل`, `بنا`, `وزیر اعظم`, `آب و ہوا` |
| Religious text | honorifics `ﷺ ؓ ؒ ؑ`, short Quranic Arabic quotations |
| Poetry | a ghazal couplet (tests rhythm and izafat) |
| Prosody | questions, exclamations, lists, long paragraphs |
| Names & places | `مظفرگڑھ`, `خیبر پختونخوا`, common Pakistani personal names |
| Phoneme coverage | aspirates, retroflexes, `ں`, `ق خ غ ژ` |

| Metric | What it tells you | Tool |
| :--- | :--- | :--- |
| **CER** (ASR run on the output) | Intelligibility | Whisper or an Urdu-tuned Whisper |
| **Speaker similarity** | How close the clone is to the reference voice | Cosine similarity of WavLM/ECAPA speaker-verification embeddings |
| **UTMOS** | A rough naturalness score | Treat with caution; it was trained on English |
| **MOS / A-B preference** | The real verdict | A blind Google Form with 15+ native listeners |
| **RTF** (real-time factor) | Speed | Measure on a GPU *and* on an ordinary CPU laptop |

---

## 🆕 Ethics, Safety & Legal

Voice-cloning scam calls and political deepfakes are a real problem in Pakistan, and critics will raise them on launch day. Build these safeguards in from v0.1:

- [ ] Consent attestation in the Studio, and a spoken consent phrase for uploads on the public demo.
- [ ] AudioSeal watermark on by default, plus a public detector.
- [ ] **Don't publish preset voices made from dataset speakers.** Common Voice and IndicVoices-R contributors agreed to dataset use, not to becoming a named voice anyone can clone. Use your own voice, or volunteers who signed a release.
- [ ] 🆕 **Voice-donation consent form** that says exactly how recordings are used (training a public model, and under which license) and lets donors withdraw before each new release.
- [ ] 🆕 **Partner audio:** a podcaster's or radio station's license covers using the audio for training. It doesn't cover turning a host into a cloneable preset voice; that needs the person's own written consent.
- [ ] No celebrity or politician voices in demos or samples.
- [ ] An `ETHICS.md` acceptable-use policy, linked from the README, the model card, and the Space. Point out that impersonation and fraud are crimes under local law (e.g., Pakistan's PECA).
- [ ] A `NOTICE` file with the dataset attributions CC-BY requires, and the full license chain.

---

## 🆕 Risks & Mitigations

| Risk | Mitigation |
| :--- | :--- |
| The base model's license turns out to be non-commercial | Verify it in Phase 0. The `TTSBackend` interface makes swapping models cheap. |
| The fine-tune still sounds flat after 5–10 h | Start from a model that already knows Urdu, put data quality ahead of quantity, and use your own gold data in the final stage. |
| The accent stays Indian or Arabic (the problem stock models already have) | Accent-tag all data, use IndicVoices-R in early stages only, and train the final stages on Pakistani speakers only. |
| Free-GPU limits stall training | Frequent checkpoints, automatic resume, and a small paid budget for the big run. |
| The model forgets English words | Keep 10–20% English and code-switched data in every stage. |
| Scope creep | Ship v0.1 on the stock model. Roman Urdu, poetry mode and other languages wait for v1.x. |
| Misuse and bad press | Consent, watermarking and a clear policy from v0.1, not from v1.0. |
| 🆕 Pakistani data partners say no, or agreements take months | Start the voice-donation drive at v0.1, use CC-BY YouTube and paid voice actors, and remember that a smaller, cleaner dataset beats a large, messy one. |
| 🆕 Output stays flat even after fine-tuning | Emotion reference clips (v1.0), acted emotion scripts, and an LLM-based model with emotion tags (v2.0). |

---

## 🆕 Stage 2 — ElevenLabs-Level Urdu *(v2.0, ~12–18 months, team of 2–4)*

**Goal:** native Pakistani listeners can't reliably tell your output from a real Pakistani speaker, including the English words and the emotion.

### 2.1 The data engine (most of the work)

- [ ] Collect **500–2,000 hours** of clean Pakistani Urdu, at least half of it conversational or expressive. Every source needs a CC license or written permission (see the Phase 2 table).
- [ ] Cover men and women, all ages, and many cities (Karachi, Lahore, Islamabad, Peshawar, Quetta, Multan, Hyderabad). Tag regionally accented Urdu (Punjabi-, Pashto- or Sindhi-accented) as such: you'll want accent control later, and it's a bridge to Stage 3.
- [ ] Pay or credit native Pakistani annotators to check transcripts and emotion labels (e.g., in Label Studio). Most of the final quality comes from this step.
- [ ] Build a **code-switch-aware Urdu ASR** model (Whisper fine-tuned on Pakistani speech). The data engine needs it to transcribe thousands of hours, and it's a useful release on its own.

### 2.2 The model

- [ ] Move to an **LLM-based TTS** (a text language model plus a neural audio codec). Its text side reads the whole sentence or paragraph, which helps with the hardest problems: missing aerab (reading `کل` as *kal* or *kul* from context), intonation that flows across sentences, and emotion that matches the meaning.
- [ ] When choosing a base model, check:
  1. the license of the code *and* the weights;
  2. how efficiently its tokenizer handles Urdu script (many split Urdu into tiny pieces, which makes training slower and worse);
  3. whether its text model already reads Urdu well;
  4. whether it has working fine-tuning scripts.
- [ ] **Emotion and sound tags** in the text, learned from the Phase 2 labels: `[خوشی]`, `[ہنسی]`, `[سرگوشی]` (or `[happy]`, `[laughs]`, `[whispers]`).
- [ ] **Accent control** (standard Pakistani, Punjabi-accented, and so on).
- [ ] Generate long scripts with paragraph context, not sentence by sentence.

### 2.3 Compute and funding

- Rough budget: **~\$1,000–\$5,000** of GPU time (several multi-day runs on 4–8 rented A100/H100 GPUs), plus voice actors and annotators.
- Apply to startup cloud-credit programs (Google, Microsoft and AWS all run them), Hugging Face community grants, Pakistani technology funds, and university labs with GPU clusters (e.g., NUST, LUMS, FAST). Your v1.0 users and benchmark scores are the proof you show them.

### 2.4 How you'll know you've made it

Run blind listening tests with 30+ native Pakistani listeners:

| Check | Target |
| :--- | :--- |
| Naturalness (MOS, 1–5) | ≥ 4.3 (real recordings usually score about 4.5) |
| Accent | Listeners say "Pakistani" for ≥ 90% of samples |
| English words | Judged natural in ≥ 90% of mixed sentences |
| Emotion | Listeners identify the intended emotion far above chance |

> [!CAUTION]
> Be careful with head-to-head comparisons against ElevenLabs. Their terms say you must not use their output "to research and develop products, models and services that compete with ElevenLabs", and that may cover benchmarking. Prefer absolute scores like the ones above, or get legal advice before publishing a comparison. Never train on their output.

### 2.5 Team

- **ML engineer:** training and evaluation.
- **Data lead:** the pipeline and partnerships.
- **Urdu linguist:** front-end rules, lexicons, annotation guidelines.
- **Community lead:** voice donations, a Discord or WhatsApp group, docs.

One person can cover two roles.

---

## 🆕 Stage 3 — Regional Languages *(v3.x, starts after v1.0)*

Start each new language by fine-tuning your Urdu model, not from scratch. These languages share the Perso-Arabic script, a lot of vocabulary and many sounds with Urdu, so each should need much less data than Urdu did.

| Language | Script | What's different from Urdu | Data situation |
| :--- | :--- | :--- | :--- |
| **Punjabi (Shahmukhi)** | Perso-Arabic, very close to Urdu | **Tonal.** Where the spelling has `ھ` after a voiced consonant (e.g., `گھوڑا`), Punjabi uses a tone instead of aspiration, so Urdu's `ھ` rules give the wrong sound. Retroflex `ݨ` is common. | Most public Punjabi data is Indian Punjabi in Gurmukhi script. You need Pakistani Shahmukhi recordings; Gurmukhi↔Shahmukhi transliteration can help you reuse text. |
| **Sindhi** | Perso-Arabic Sindhi alphabet (52 letters) | Four **implosive** consonants (`ٻ ڄ ڏ ڳ`). Its standard k is `ڪ`, so Urdu's `ك → ک` rule would corrupt Sindhi text. | Some data exists, but much of it is Indian Sindhi (often in Devanagari). Check where the speakers are from. |
| **Saraiki** | Perso-Arabic with extra letters | Also has implosives (often written `ٻ ڄ ݙ ڳ`; spelling conventions vary) and `ݨ`. | Almost no data or tools exist. This is the biggest "first-ever" opportunity, but you will collect nearly everything yourself. |

- [ ] **Suggested order:** Punjabi first (the largest audience in Pakistan and the script closest to Urdu), then Sindhi (a stronger written standard and more text), then Saraiki.
- [ ] **Consider Pashto too:** it has more native speakers in Pakistan than Sindhi or Saraiki. It has its own extra letters (`ټ ډ ړ ږ ښ ګ ڼ ځ څ`), so it needs its own normalizer rules. Balochi could follow later.
- [ ] For each language you need a native-speaker linguist, its own number words and lexicons, its own benchmark (like UrduTTS-Bench), and a consent-based recording drive in that region.
- [ ] Speakers of these languages often mix in Urdu and English, so the code-switching work from Urdu carries over directly.

---

## 🆕 Future Ideas

- A poetry mode with meter-aware pacing for ghazal and nazm.
- A neural diacritizer that adds aerab automatically (Stage 2's LLM-based model may make it unnecessary).
- Speech-to-speech voice conversion, and a local dubbing pipeline (Urdu ASR → translation → TTS).
- A low-latency streaming mode for voice assistants, and an Android app built on sherpa-onnx.

---

## Honest Notes on Costs & Expectations

| Item | Realistic Cost |
| :--- | :--- |
| Urdu normalizer, data scripts, UI, post-processor, GitHub, HF hosting | **\$0** |
| Prototype fine-tune (5–10 hrs data) | **\$0** (Kaggle / Colab free GPU) |
| v1.0 strong fine-tune (100–200 hrs data) | **\$0** (slow, multi-week Kaggle runs) *or* **~\$10–\$30 per run** (1–2 days on rented RTX 4090 / A100). ✏️ **Budget for 3–5 runs** to cover failures and tuning: **~\$30–\$100** in total. |
| 🆕 HF demo Space with ZeroGPU | **\$0** if the free allowance is enough, otherwise HF PRO at **≈ \$9/month** |
| 🆕 v2.0 ElevenLabs-level Urdu (Stage 2) | **~\$1,000–\$5,000** in GPU time, plus voice actors and annotators. Aim to cover it with cloud credits and grants. |
| External APIs needed | **None (\$0 forever)** |

> [!TIP]
> **Best order to prove this fast:** Don't wait until the end to push to GitHub. Start with **Phase 0 + Phase 1** (baseline tests + the Urdu Text Normalizer + Repo Skeleton + CI tests) this week. It's useful on its own, works 100% locally on your PC, and builds real, authentic commit history right from Day 1. 🆕 Then aim for **v0.1 on the stock model by ~Week 5**, before any fine-tuning.

---

## 🆕 Suggested Repo Layout

```text
urdu-voice-studio/
├── urdu_normalizer/        # pip-installable text front-end (Phase 1)
│   ├── lexicons/           # loanwords.csv, heteronyms.csv, honorifics.csv, acronyms.csv
│   └── tests/golden/       # input → expected-output TSV files
├── data_pipeline/          # download, clean, filter, align, build manifests (Phase 2)
├── training/               # configs, train/resume scripts, eval hooks (Phase 3)
├── backends/               # TTSBackend interface + omnivoice/ (+ others later)
├── audio_polish/           # reference QC/cleanup, mastering, stitching, watermark (Phase 4)
├── studio/                 # web UI, CLI, REST API (Phase 5)
├── eval/                   # UrduTTS-Bench sentences + metric scripts
├── asr/                    # code-switch-aware Urdu ASR for the data engine (Stage 2)
├── notebooks/              # Colab / Kaggle notebooks
├── docs/                   # README_ur.md, DATASET_CARD.md, MODEL_CARD.md, ETHICS.md
├── NOTICE                  # dataset attributions + license chain
└── pyproject.toml
```

---

## 🆕 References Checked in This Review (December 2026)

- OmniVoice model card (license, languages): https://huggingface.co/k2-fsa/OmniVoice · paper: https://arxiv.org/abs/2604.00688
- F5-TTS checkpoint license (CC-BY-NC-4.0 because of Emilia): https://huggingface.co/SWivid/F5-TTS · code: https://github.com/SWivid/F5-TTS
- IndicVoices-R (CC-BY-4.0, Urdu ≈ 78.6 h, 460 speakers): https://ai4bharat.iitm.ac.in/indicvoices_r
- AudioSeal (MIT, including weights): https://github.com/facebookresearch/audioseal
- Hugging Face ZeroGPU hosting rules: https://huggingface.co/docs/hub/spaces-zerogpu
- Existing Urdu efforts: https://huggingface.co/suhaibrashid17/XTTS-v2-Urdu-FT · https://huggingface.co/AhsanTalal/urdu-matcha-tts
- ElevenLabs terms of use (no using their output to build competing models): https://elevenlabs.io/terms-of-use
