"""English words inside Urdu text: acronyms and common loanwords in Urdu script.

Spellings follow Pakistani usage (English /t/ and /d/ become retroflex ٹ and ڈ,
as in ڈاکٹر and ٹیلی فون). Unknown words are left in Latin script and reported,
so users can add them to their pronunciation dictionary.
"""

from __future__ import annotations

import re
from typing import Callable

LETTER_NAMES = {
    "A": "اے", "B": "بی", "C": "سی", "D": "ڈی", "E": "ای", "F": "ایف", "G": "جی",
    "H": "ایچ", "I": "آئی", "J": "جے", "K": "کے", "L": "ایل", "M": "ایم", "N": "این",
    "O": "او", "P": "پی", "Q": "کیو", "R": "آر", "S": "ایس", "T": "ٹی", "U": "یو",
    "V": "وی", "W": "ڈبلیو", "X": "ایکس", "Y": "وائی", "Z": "زیڈ",
}

# Acronyms read as words rather than letter by letter.
WORD_ACRONYMS = {
    "NADRA": "نادرا", "WAPDA": "واپڈا", "NEPRA": "نیپرا", "PEMRA": "پیمرا", "OGRA": "اوگرا",
    "SUPARCO": "سپارکو", "NASA": "ناسا", "NATO": "نیٹو", "UNESCO": "یونیسکو",
    "UNICEF": "یونیسیف", "FIFA": "فیفا", "OPEC": "اوپیک", "COVID": "کووڈ", "LASER": "لیزر",
    "RADAR": "ریڈار", "PIN": "پن", "ASAP": "اے ایس اے پی",
}

LOANWORDS = {
    # technology
    "video": "ویڈیو", "mobile": "موبائل", "online": "آن لائن", "offline": "آف لائن",
    "subscribe": "سبسکرائب", "download": "ڈاؤن لوڈ", "upload": "اپ لوڈ",
    "software": "سافٹ ویئر", "hardware": "ہارڈ ویئر", "computer": "کمپیوٹر",
    "laptop": "لیپ ٹاپ", "internet": "انٹرنیٹ", "website": "ویب سائٹ", "app": "ایپ",
    "phone": "فون", "call": "کال", "message": "میسج", "email": "ای میل", "channel": "چینل",
    "like": "لائک", "share": "شیئر", "comment": "کمنٹ", "link": "لنک", "page": "پیج",
    "post": "پوسٹ", "story": "اسٹوری", "live": "لائیو", "update": "اپ ڈیٹ",
    "setting": "سیٹنگ", "settings": "سیٹنگز", "button": "بٹن", "click": "کلک",
    "account": "اکاؤنٹ", "password": "پاس ورڈ", "data": "ڈیٹا", "file": "فائل",
    "folder": "فولڈر", "photo": "فوٹو", "camera": "کیمرہ", "screen": "اسکرین",
    "game": "گیم", "hang": "ہینگ", "charge": "چارج", "charger": "چارجر",
    "battery": "بیٹری", "wifi": "وائی فائی", "bluetooth": "بلوٹوتھ", "system": "سسٹم",
    "technology": "ٹیکنالوجی", "voice": "وائس", "studio": "اسٹوڈیو", "clone": "کلون",
    "artificial": "آرٹیفیشل", "intelligence": "انٹیلیجنس",
    "youtube": "یوٹیوب", "facebook": "فیس بک", "whatsapp": "واٹس ایپ", "google": "گوگل",
    "instagram": "انسٹاگرام", "tiktok": "ٹک ٹاک", "twitter": "ٹوئٹر", "netflix": "نیٹ فلکس",
    # everyday
    "please": "پلیز", "thanks": "تھینکس", "thank": "تھینک", "sorry": "سوری", "okay": "اوکے",
    "ok": "اوکے", "hello": "ہیلو", "hi": "ہائے", "bye": "بائے", "welcome": "ویلکم",
    "time": "ٹائم", "ticket": "ٹکٹ", "bus": "بس", "car": "کار", "train": "ٹرین",
    "tension": "ٹینشن", "plan": "پلان", "idea": "آئیڈیا", "problem": "پرابلم",
    "information": "انفارمیشن", "news": "نیوز", "music": "میوزک", "song": "سانگ",
    "movie": "مووی", "film": "فلم", "drama": "ڈرامہ", "episode": "ایپیسوڈ", "season": "سیزن",
    # work and study
    "doctor": "ڈاکٹر", "hospital": "ہسپتال", "school": "اسکول", "college": "کالج",
    "university": "یونیورسٹی", "office": "آفس", "meeting": "میٹنگ", "team": "ٹیم",
    "project": "پروجیکٹ", "service": "سروس", "report": "رپورٹ", "test": "ٹیسٹ",
    "exam": "ایگزام", "result": "رزلٹ", "class": "کلاس", "teacher": "ٹیچر",
    "student": "اسٹوڈنٹ", "book": "بک", "job": "جاب", "interview": "انٹرویو",
    "salary": "سیلری", "boss": "باس", "manager": "مینیجر", "company": "کمپنی",
    "business": "بزنس", "market": "مارکیٹ", "order": "آرڈر", "delivery": "ڈیلیوری",
    "price": "پرائس", "sale": "سیل", "shop": "شاپ", "bank": "بینک", "card": "کارڈ",
    "cash": "کیش", "loan": "لون", "government": "گورنمنٹ", "minister": "منسٹر",
    "police": "پولیس", "court": "کورٹ", "case": "کیس",
    # sport
    "cricket": "کرکٹ", "match": "میچ", "player": "پلیئر", "coach": "کوچ", "score": "اسکور",
}

_LATIN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z']*")


def spell_letters(word: str) -> str:
    return " ".join(LETTER_NAMES[c] for c in word.upper() if c in LETTER_NAMES)


def convert_english(
    text: str,
    record: Callable[[str, str], None] | None = None,
    unknown: list[str] | None = None,
) -> str:
    """Write acronyms and known English words in Urdu script; keep unknown words."""

    def repl(m: re.Match[str]) -> str:
        word = m.group(0)
        bare = word.strip("'")
        out: str | None = None
        if bare.isupper() and len(bare) >= 2:
            out = WORD_ACRONYMS.get(bare) or (spell_letters(bare) if len(bare) <= 5 else None)
        if out is None:
            low = bare.lower()
            if low in LOANWORDS:
                out = LOANWORDS[low]
            elif low.endswith("s") and low[:-1] in LOANWORDS:
                out = LOANWORDS[low[:-1]] + "ز"
            elif len(bare) == 1 and bare.isupper():
                out = LETTER_NAMES.get(bare)
        if out is None:
            if unknown is not None and word not in unknown:
                unknown.append(word)
            return word
        if record:
            record(word, out)
        return out

    return _LATIN_WORD_RE.sub(repl, text)
