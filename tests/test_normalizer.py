import pytest

from raaz_voice.normalizer import NormalizeOptions, normalize
from raaz_voice.normalizer.numbers import UNITS, int_to_words, time_to_words


def n(text, **opts):
    return normalize(text, NormalizeOptions(**opts)).text


def test_units_table_is_complete_and_unique():
    assert len(UNITS) == 100
    assert len(set(UNITS)) == 100


@pytest.mark.parametrize(
    "value, words",
    [
        (0, "صفر"),
        (47, "سینتالیس"),
        (99, "ننانوے"),
        (100, "ایک سو"),
        (2026, "دو ہزار چھبیس"),
        (150000, "ایک لاکھ پچاس ہزار"),
        (1500000, "پندرہ لاکھ"),
        (25000000, "دو کروڑ پچاس لاکھ"),
        (3000000000, "تین ارب"),
    ],
)
def test_int_to_words(value, words):
    assert int_to_words(value) == words


def test_years_and_colloquial_hundreds():
    assert n("سن 1947 میں") == "سن انیس سو سینتالیس میں"
    assert n("1500 روپے") == "پندرہ سو روپے"
    assert n("1500 روپے", number_style="standard") == "ایک ہزار پانچ سو روپے"
    assert n("2026") == "دو ہزار چھبیس"


def test_percent_decimal_currency():
    assert n("15%") == "پندرہ فیصد"
    assert n("3.25") == "تین اعشاریہ دو پانچ"
    assert n("قیمت Rs. 1,500 ہے") == "قیمت پندرہ سو روپے ہے"
    assert n("Rs 15,00,000") == "پندرہ لاکھ روپے"
    assert n("$100") == "ایک سو ڈالر"


@pytest.mark.parametrize(
    "h, m, words",
    [
        (1, 30, "ڈیڑھ بجے"),
        (2, 30, "ڈھائی بجے"),
        (3, 30, "ساڑھے تین بجے"),
        (2, 15, "سوا دو بجے"),
        (4, 45, "پونے پانچ بجے"),
        (12, 45, "پونے ایک بجے"),
        (5, 0, "پانچ بجے"),
        (3, 10, "تین بج کر دس منٹ"),
    ],
)
def test_times(h, m, words):
    assert time_to_words(h, m) == words


def test_time_in_text_does_not_double_baje():
    assert n("میں 3:30 بجے آؤں گا") == "میں ساڑھے تین بجے آؤں گا"


def test_dates_phone_cnic():
    assert n("22/12/2026") == "بائیس دسمبر دو ہزار چھبیس"
    assert n("0300-1234567") == "صفر تین صفر صفر، ایک دو تین چار پانچ چھ سات"
    assert n("12345-1234567-1") == "ایک دو تین چار پانچ، ایک دو تین چار پانچ چھ سات، ایک"


def test_ordinals_and_ranges():
    assert n("5واں") == "پانچواں"
    assert n("21st صدی") == "اکیسویں صدی"
    assert n("10-15 منٹ") == "دس سے پندرہ منٹ"


def test_list_with_commas_is_not_one_number():
    assert n("1,2,3") == "ایک، دو، تین"
    assert n("میں نے 5, 6 کہا") == "میں نے پانچ, چھ کہا"


def test_urdu_and_arabic_digits():
    assert n("۲۰۲۶") == "دو ہزار چھبیس"
    assert n("٤٧") == "سینتالیس"


def test_unicode_arabic_letters_become_urdu():
    # Arabic kaf/yeh/heh typed instead of Urdu keheh/farsi yeh/heh goal
    assert n("كيا") == "کیا"
    assert n("اللهم") == "اللہم"
    assert n("پا\u200cکستان") == "پاکستان"


def test_honorifics():
    assert n("محمد ﷺ نے فرمایا") == "محمد صلی اللہ علیہ وآلہ وسلم نے فرمایا"
    assert n("محمد ﷺ", salawat="short") == "محمد صلی اللہ علیہ وسلم"
    assert n("حضرت علی\u0613") == "حضرت علی رضی اللہ عنہ"
    assert n("امام\u0612") == "امام رحمۃ اللہ علیہ"


def test_english_words_and_acronyms():
    out = normalize("میرا mobile hang ہو گیا، PTI اور NADRA کی videos دیکھیں")
    assert out.text == "میرا موبائل ہینگ ہو گیا، پی ٹی آئی اور نادرا کی ویڈیوز دیکھیں"
    assert normalize("یہ xylophone ہے").unknown_english == ["xylophone"]
    assert n("میرا mobile", english_mode="keep") == "میرا mobile"


def test_aerab_kept_by_default_and_strippable():
    assert n("کُل") == "کُل"
    assert n("کُل", strip_diacritics=True) == "کل"


def test_lexicon_and_respelling():
    lex = {"Raaz": "راز", "مظفرگڑھ": "مُظَفّر گڑھ"}
    assert normalize("Raaz Voice", lexicon=lex).text == "راز وائس"
    assert normalize("مظفرگڑھ شہر", lexicon=lex).text == "مُظَفّر گڑھ شہر"
    assert n("وہ {کل|کُل} رقم") == "وہ کُل رقم"


def test_inline_tags_pass_through():
    assert n("[laughter] یہ 5 منٹ") == "[laughter] یہ پانچ منٹ"


def test_changes_are_reported():
    result = normalize("15% اور PTI")
    assert ("15%", "پندرہ فیصد") in result.changes
    assert ("PTI", "پی ٹی آئی") in result.changes


def test_other_languages_get_light_cleanup_only():
    assert normalize("Hello 15 world", NormalizeOptions(lang="en")).text == "Hello 15 world"
