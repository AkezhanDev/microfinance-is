"""Fuzzy name matching for bank texts: Cyrillic or Latin, initials, small typos.

Plain code, no model. Used by the rules and by the tool find_clients.
"""
import re
import unicodedata

from ..models import Client

_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i", "й": "i",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
    "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ә": "a", "ғ": "g", "қ": "k", "ң": "n", "ө": "o", "ұ": "u", "ү": "u", "һ": "h", "і": "i",
}
# Cyrillic letters that look like Latin ones. Inside a word that mixes both scripts ("Веkоvа") they are read as Latin.
_LOOKALIKE = {"а": "a", "в": "b", "е": "e", "к": "k", "м": "m", "н": "h", "о": "o", "р": "p", "с": "c", "т": "t", "у": "y", "х": "x"}
_STOP = {"for", "the", "and", "loan", "credit", "payment", "pay", "paid", "installment", "from", "contract", "mr", "mrs", "client", "customer"}


def clean(text):
    """The text without accents and without invisible characters (zero-width signs and the like)."""
    plain = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in plain if unicodedata.category(ch) not in ("Mn", "Cf"))


def latin(text):
    """Lower case, Cyrillic turned into Latin letters. A word that mixes both scripts is read with Latin lookalikes."""
    out = []
    for word in re.split(r"(\W+)", clean(text).lower()):
        if re.search("[a-z]", word) and re.search("[\u0400-\u04ff]", word):
            word = "".join(_LOOKALIKE.get(ch, ch) for ch in word)
        out.append("".join(_CYR.get(ch, ch) for ch in word))
    return "".join(out)


def tokens(text):
    """Words of a text as Latin lower case. A one-letter word is kept: it can be an initial."""
    return [w for w in re.findall(r"[a-z']+", latin(text)) if w not in _STOP]


def distance(a, b):
    """Edit distance (insert, delete, change one letter). Small words only, so a plain table is enough."""
    if abs(len(a) - len(b)) > 2:
        return 3
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        new = [i]
        for j, cb in enumerate(b, 1):
            new.append(min(row[j] + 1, new[j - 1] + 1, row[j - 1] + (ca != cb)))
        row = new
    return row[-1]


def _allowed(word):
    """How many mistakes we accept: none in short words, one in normal words, two in long words."""
    return 0 if len(word) < 4 else 1 if len(word) < 8 else 2


def word_score(name_word, text_words):
    """1.0 for the same word (small typos allowed), 0.5 for an initial, else 0."""
    best = 0.0
    for w in text_words:
        if len(w) == 1:
            best = max(best, 0.5 if w == name_word[0] else 0.0)
        elif len(name_word) > 1 and distance(w, name_word) <= _allowed(name_word):
            return 1.0
    return best


# Words that often stand next to a name in a bank text. A word that is none of these, and is not the client's
# first name, next to the surname means "another person" (Zhanar Bekova is not Aigerim Bekova).
BANK_WORDS = {
    "oplata", "opłata", "kredit", "kredita", "perevod", "platezh", "platyozh", "dogovor", "dogovoru", "vznos", "pogashenie",
    "pogasheniya", "zaym", "zayma", "spasibo", "thanks", "thank", "you", "please", "pls", "repeat", "monthly", "first",
    "second", "last", "tg", "kzt", "tenge", "express", "standard", "business", "installment", "again", "extra",
}


BANK_WORDS |= {latin(w) for w in (  # the same kind of words in Russian and Kazakh (written as in a bank text)
    "ежемесячный", "ежемесячная", "ежемесячно", "взнос", "платеж", "платёж", "оплата", "оплатил", "оплатила", "погашение",
    "кредит", "кредита", "займ", "займа", "заём", "договор", "договору", "перевод", "очередной", "очередной", "повтор",
    "повторный", "дубль", "дубликат", "за", "по", "на", "аннуитет", "спасибо", "пожалуйста", "ай", "айлық", "төлем",
    "несие", "қарыз", "шарт", "қайталау", "үшін", "сайын", "жарна", "бойынша", "төледі", "ноябрь", "октябрь", "декабрь", "месяц", "график", "частичный", "полный",
)}

DIGRAPHS = {"zh", "kh", "ts", "ch", "sh", "yu", "ya"}


def other_person_next_to(first, last, text_words):
    """True when the word before or after the surname is a different given name or a different initial."""
    for i, word in enumerate(text_words):
        if len(word) < 2 or distance(word, last) > _allowed(last):
            continue
        for j in (i - 1, i + 1):
            if not 0 <= j < len(text_words):
                continue
            near = text_words[j]
            if near in BANK_WORDS:
                continue
            if len(near) == 1 or near in DIGRAPHS:  # an initial (one Cyrillic letter can become two Latin ones: Ж -> zh)
                if not first.startswith(near):
                    return True
            elif len(near) == 2:
                continue  # a short word such as "za" or "po"
            elif distance(near, first) > _allowed(first) and distance(near, last) > _allowed(last):
                return True
    return False


def client_score(full_name, text_words, strict=True):
    """Points of one client for a text. The surname must match as a full word; the first name may be an initial.

    A different given name next to the surname cancels the match (not with strict=False).
    """
    words = tokens(full_name)
    if len(words) < 2:
        return 0.0
    first, last = words[0], words[-1]
    surname = word_score(last, text_words)
    if surname < 1.0 or (strict and other_person_next_to(first, last, text_words)):
        return 0.0
    return surname + word_score(first, text_words)


def match_clients(text, limit=5):
    """Clients whose name is in the text, best first: [(client, score)]. Score 2 = both words, 1.5 = initial."""
    words = tokens(text)
    if not words:
        return []
    found = [(c, client_score(c.full_name, words)) for c in Client.objects.all()]
    found = [(c, s) for c, s in found if s >= 1.0]
    found.sort(key=lambda pair: (-pair[1], pair[0].pk))
    return found[:limit]


def unique_client(text):
    """The one client that clearly matches the text, or None (no match, or two clients match equally well)."""
    found = match_clients(text, limit=2)
    if not found:
        return None
    if len(found) == 2 and found[0][1] == found[1][1]:
        return None
    words = tokens(text)  # a text that names several clients is about none of them, even when "and" or "also" hides a name
    if sum(1 for c in Client.objects.all() if client_score(c.full_name, words, strict=False) >= 1.5) > 1:
        return None
    return found[0][0]
