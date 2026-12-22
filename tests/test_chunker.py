from raaz_voice.normalizer.chunker import ChunkOptions, split_script


def test_sentences_and_paragraph_pauses():
    chunks = split_script("پہلا جملہ یہاں ہے۔ دوسرا جملہ بھی یہاں ہے۔\n\nنیا پیراگراف یہاں شروع ہوتا ہے۔")
    assert [c.text for c in chunks] == [
        "پہلا جملہ یہاں ہے۔",
        "دوسرا جملہ بھی یہاں ہے۔",
        "نیا پیراگراف یہاں شروع ہوتا ہے۔",
    ]
    assert chunks[0].pause_after_ms == 400
    assert chunks[1].pause_after_ms == 800
    assert chunks[-1].pause_after_ms == 0


def test_question_and_exclamation_split():
    chunks = split_script("آپ کیسے ہیں آج؟ میں بالکل ٹھیک ہوں!")
    assert len(chunks) == 2


def test_long_sentence_splits_at_commas():
    sentence = "، ".join(["یہ ایک لمبا حصہ ہے جس میں کئی الفاظ ہیں"] * 4) + "۔"
    chunks = split_script(sentence, ChunkOptions(max_words=20))
    assert len(chunks) >= 2
    assert all(c.words <= 20 for c in chunks)
    assert chunks[0].pause_after_ms == 150


def test_numbers_and_times_are_not_split():
    chunks = split_script("قیمت 1,500 روپے ہے اور وقت 3:30 بجے ہے۔")
    assert len(chunks) == 1


def test_rs_abbreviation_does_not_end_sentence():
    chunks = split_script("آج اس کی قیمت Rs. 500 ہے۔")
    assert len(chunks) == 1


def test_explicit_pauses():
    chunks = split_script('پہلی بات یہ ہے [pause 1.5] دوسری بات یہ ہے <break time="700ms"/> تیسری بات یہ ہے')
    assert [c.pause_after_ms for c in chunks] == [1500, 700, 0]


def test_emotion_tags_switch_emotion():
    chunks = split_script("[خوش] آج بہت اچھا دن ہے۔ واقعی بہت اچھا ہے۔ [sad] مگر کل بارش ہوگی۔")
    assert [c.emotion for c in chunks] == ["happy", "happy", "sad"]
    assert "[" not in chunks[0].text


def test_dialogue_lines_use_saved_voice_names():
    script = "علی: السلام علیکم، کیا حال ہے؟\nسارہ: میں ٹھیک ہوں، شکریہ۔\nNote: this line has no voice"
    chunks = split_script(script, speakers={"علی", "سارہ"})
    assert [c.speaker for c in chunks] == ["علی", "سارہ", None]
    assert chunks[0].text.startswith("السلام")


def test_short_sentences_are_merged():
    chunks = split_script("جی۔ میں آج بازار جا رہا ہوں۔")
    assert len(chunks) == 1
