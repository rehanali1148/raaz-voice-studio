"""Spoken Urdu for numbers, years, decimals, times, dates, currency and phone numbers."""

from __future__ import annotations

import re
from typing import Callable

# Urdu number words 0-99 are irregular, so they need a full table.
UNITS = [
    "صفر", "ایک", "دو", "تین", "چار", "پانچ", "چھ", "سات", "آٹھ", "نو",
    "دس", "گیارہ", "بارہ", "تیرہ", "چودہ", "پندرہ", "سولہ", "سترہ", "اٹھارہ", "انیس",
    "بیس", "اکیس", "بائیس", "تئیس", "چوبیس", "پچیس", "چھبیس", "ستائیس", "اٹھائیس", "انتیس",
    "تیس", "اکتیس", "بتیس", "تینتیس", "چونتیس", "پینتیس", "چھتیس", "سینتیس", "اڑتیس", "انتالیس",
    "چالیس", "اکتالیس", "بیالیس", "تینتالیس", "چوالیس", "پینتالیس", "چھیالیس", "سینتالیس", "اڑتالیس", "انچاس",
    "پچاس", "اکیاون", "باون", "ترپن", "چون", "پچپن", "چھپن", "ستاون", "اٹھاون", "انسٹھ",
    "ساٹھ", "اکسٹھ", "باسٹھ", "تریسٹھ", "چونسٹھ", "پینسٹھ", "چھیاسٹھ", "سڑسٹھ", "اڑسٹھ", "انہتر",
    "ستر", "اکہتر", "بہتر", "تہتر", "چوہتر", "پچہتر", "چھہتر", "ستتر", "اٹھہتر", "اناسی",
    "اسی", "اکیاسی", "بیاسی", "تراسی", "چوراسی", "پچاسی", "چھیاسی", "ستاسی", "اٹھاسی", "نواسی",
    "نوے", "اکانوے", "بانوے", "ترانوے", "چورانوے", "پچانوے", "چھیانوے", "ستانوے", "اٹھانوے", "ننانوے",
]
assert len(UNITS) == 100

# South Asian grouping: lakh, crore, arab, kharab (not million/billion).
SCALES = (
    (10**11, "کھرب"),
    (10**9, "ارب"),
    (10**7, "کروڑ"),
    (10**5, "لاکھ"),
    (1000, "ہزار"),
    (100, "سو"),
)

MONTHS = [
    "جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون",
    "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر",
]

ORDINALS_MASC = {1: "پہلا", 2: "دوسرا", 3: "تیسرا", 4: "چوتھا", 6: "چھٹا"}
ORDINALS_FEM = {1: "پہلی", 2: "دوسری", 3: "تیسری", 4: "چوتھی", 6: "چھٹی"}

MAX_SPOKEN_INT = 10**13 - 1  # beyond this, read digit by digit

Recorder = Callable[[str, str], None]


def int_to_words(n: int) -> str:
    """1947 -> ایک ہزار نو سو سینتالیس, 1500000 -> پندرہ لاکھ."""
    if n < 0:
        return "منفی " + int_to_words(-n)
    if n < 100:
        return UNITS[n]
    parts: list[str] = []
    for value, name in SCALES:
        if n >= value:
            q, n = divmod(n, value)
            parts.append(f"{int_to_words(q)} {name}")
    if n:
        parts.append(UNITS[n])
    return " ".join(parts)


def hundreds_style(n: int) -> str:
    """Years and colloquial amounts: 1947 -> انیس سو سینتالیس, 1500 -> پندرہ سو."""
    hi, lo = divmod(n, 100)
    words = f"{UNITS[hi]} سو"
    return f"{words} {UNITS[lo]}" if lo else words


def number_to_words(n: int, style: str = "colloquial") -> str:
    """Integers, using the hundreds reading for 1100-1999 when style is colloquial."""
    if style == "colloquial" and 1100 <= n <= 1999:
        return hundreds_style(n)
    return int_to_words(n)


def digits_to_words(digits: str) -> str:
    """Phone/CNIC style: 0300 -> صفر تین صفر صفر."""
    return " ".join(UNITS[int(d)] for d in digits if d.isdigit())


def decimal_to_words(text: str, style: str = "colloquial") -> str:
    """3.25 -> تین اعشاریہ دو پانچ."""
    whole, _, frac = text.replace(",", "").partition(".")
    words = number_to_words(int(whole or "0"), style)
    if frac:
        words += " اعشاریہ " + digits_to_words(frac)
    return words


def time_to_words(hour: int, minute: int, period: str = "") -> str:
    """3:30 -> ساڑھے تین بجے, 1:30 -> ڈیڑھ بجے, 4:45 -> پونے پانچ بجے."""
    h12 = hour % 12 or 12
    nxt = h12 % 12 + 1
    if minute == 0:
        words = f"{UNITS[h12]} بجے"
    elif minute == 15:
        words = f"سوا {UNITS[h12]} بجے"
    elif minute == 30:
        words = {1: "ڈیڑھ بجے", 2: "ڈھائی بجے"}.get(h12, f"ساڑھے {UNITS[h12]} بجے")
    elif minute == 45:
        words = f"پونے {UNITS[nxt]} بجے"
    else:
        words = f"{UNITS[h12]} بج کر {UNITS[minute]} منٹ"
    period = period.lower().replace(".", "")
    if period == "am":
        words = ("رات " if h12 == 12 or h12 < 4 else "صبح ") + words
    elif period == "pm":
        words = ("دوپہر " if h12 == 12 or h12 < 4 else "شام " if h12 < 8 else "رات ") + words
    return words


def date_to_words(day: int, month: int, year: str, style: str = "colloquial") -> str:
    """22/12/2026 -> بائیس دسمبر دو ہزار چھبیس."""
    y = int(year)
    year_words = UNITS[y] if len(year) == 2 else number_to_words(y, style)
    return f"{UNITS[day]} {MONTHS[month - 1]} {year_words}"


def ordinal_to_words(n: int, suffix: str, style: str = "colloquial") -> str:
    """5واں -> پانچواں, 2ری/2ویں -> دوسری."""
    feminine = suffix in ("ویں", "ری", "ی")
    table = ORDINALS_FEM if feminine else ORDINALS_MASC
    if n in table:
        return table[n]
    return number_to_words(n, style) + ("ویں" if feminine else "واں")


_GROUPED_RE = re.compile(r"\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+")


def _int_token(raw: str, style: str) -> str:
    if "," in raw and not _GROUPED_RE.fullmatch(raw):
        # "1,2,3" is a list, not a number.
        return "، ".join(_int_token(part, style) for part in raw.split(",") if part)
    digits = raw.replace(",", "")
    if len(digits) > 1 and digits.startswith("0"):
        return digits_to_words(digits)
    n = int(digits)
    if n > MAX_SPOKEN_INT:
        return digits_to_words(digits)
    return number_to_words(n, style)


_INT = r"\d(?:[\d,]*\d)?"  # ends with a digit, so a trailing comma stays punctuation
_NUM = _INT + r"(?:\.\d+)?"

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # CNIC: 12345-1234567-1
    (re.compile(r"(?<!\d)(\d{5})-(\d{7})-(\d)(?!\d)"), "cnic"),
    # Pakistani phone numbers: +92 300 1234567, 0300-1234567
    (re.compile(r"(?<![\d+])(\+92|0092|0)[\s-]?(\d{3})[\s-]?(\d{7})(?!\d)"), "phone"),
    # Dates: 22/12/2026, 22-12-2026, 22.12.26
    (re.compile(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})(?!\d)"), "date"),
    # Times: 3:30, 03:30 PM, 3:30 بجے
    (re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)(?:\s*([AaPp]\.?[Mm]\.?))?(?:\s*بجے)?"), "time"),
    # Currency
    (re.compile(r"(?:Rs\.?|PKR|₨)\s?(" + _NUM + r")(?:\s*/-)?", re.IGNORECASE), "rupees"),
    (re.compile(r"\$\s?(" + _NUM + r")"), "dollars"),
    # Percent
    (re.compile(r"(" + _NUM + r")\s?%"), "percent"),
    # Ordinals: 5واں، 21ویں، 21st
    (re.compile(r"(?<!\d)(\d+)\s?(واں|ویں)(?![\u0600-\u06ff])"), "ordinal"),
    (re.compile(r"(?<!\d)(\d+)(?:st|nd|rd|th)\b", re.IGNORECASE), "ordinal_en"),
    # Ranges: 10-15 -> دس سے پندرہ
    (re.compile(r"(?<![\d.])(\d+)\s?[-–]\s?(\d+)(?![\d.])"), "range"),
    # Decimals and integers
    (re.compile(r"(?<![\d.])" + _INT + r"\.\d+"), "decimal"),
    (re.compile(r"(?<![\d.])" + _INT), "int"),
]


def expand_numbers(text: str, style: str = "colloquial", record: Recorder | None = None) -> str:
    """Replace every digit sequence in `text` with spoken Urdu."""

    def done(match: re.Match[str], words: str) -> str:
        if record:
            record(match.group(0), words)
        return f" {words} "

    for pattern, kind in _PATTERNS:

        def repl(m: re.Match[str], kind: str = kind) -> str:
            g = m.groups()
            if kind == "cnic":
                return done(m, "، ".join(digits_to_words(x) for x in g))
            if kind == "phone":
                prefix = "پلس نو دو" if g[0] in ("+92", "0092") else "صفر"
                return done(m, f"{prefix} {digits_to_words(g[1])}، {digits_to_words(g[2])}")
            if kind == "date":
                day, month = int(g[0]), int(g[1])
                if not (1 <= day <= 31 and 1 <= month <= 12):
                    return m.group(0)
                return done(m, date_to_words(day, month, g[2], style))
            if kind == "time":
                hour, minute = int(g[0]), int(g[1])
                if hour > 24 or minute > 59:
                    return m.group(0)
                return done(m, time_to_words(hour, minute, g[2] or ""))
            if kind == "rupees":
                return done(m, decimal_to_words(g[0], style) + " روپے")
            if kind == "dollars":
                return done(m, decimal_to_words(g[0], style) + " ڈالر")
            if kind == "percent":
                return done(m, decimal_to_words(g[0], style) + " فیصد")
            if kind == "ordinal":
                return done(m, ordinal_to_words(int(g[0]), g[1], style))
            if kind == "ordinal_en":
                return done(m, ordinal_to_words(int(g[0]), "ویں", style))
            if kind == "range":
                return done(m, f"{_int_token(g[0], style)} سے {_int_token(g[1], style)}")
            if kind == "decimal":
                return done(m, decimal_to_words(m.group(0), style))
            return done(m, _int_token(m.group(0), style))

        text = pattern.sub(repl, text)
    return text
