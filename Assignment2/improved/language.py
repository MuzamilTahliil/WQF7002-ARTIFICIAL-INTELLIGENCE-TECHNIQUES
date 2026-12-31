"""Fix 1 (risk R1, Fairness): understand number words and Malay time words.

The checks in validation.py only accept digits followed by "days" or "hours".
So "six days" and "7 hari, 2 jam sehari" were refused, although nothing was missing.
normalise_question() rewrites these words before the checks and before the model:

    "six days at three hours"   -> "6 days at 3 hours"
    "7 hari dan 2 jam sehari"   -> "7 days dan 2 hours a day"

A number word is only changed next to a day or hour word. "Which one is best?" stays the same.
"""

import re


def build_number_words():
    """Number words from 1 to 60 in English and Malay: {"six": 6, "enam": 6, ...}"""
    english = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    teens = ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
             "sixteen", "seventeen", "eighteen", "nineteen"]
    tens = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60}
    malay = ["satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "lapan", "sembilan"]

    words = {"sepuluh": 10, "sebelas": 11}
    for number, word in enumerate(english, start=1):
        words[word] = number
    for number, word in enumerate(teens, start=10):
        words[word] = number
    for ten_word, ten in tens.items():
        words[ten_word] = ten
        if ten < 60:
            for number, word in enumerate(english, start=1):
                words[ten_word + " " + word] = ten + number
    for number, word in enumerate(malay, start=1):
        words[word] = number
        if number >= 2:
            words[word + " belas"] = 10 + number             # dua belas = 12
        if 2 <= number <= 6:
            words[word + " puluh"] = number * 10             # dua puluh = 20
            if number < 6:
                for small, small_word in enumerate(malay, start=1):
                    words[word + " puluh " + small_word] = number * 10 + small
    return words


NUMBER_WORDS = build_number_words()

# Longest first, so "twenty one" is found before "one". A space may also be a hyphen.
NUMBER_PATTERN = "|".join(word.replace(" ", r"[\s-]+")
                          for word in sorted(NUMBER_WORDS, key=len, reverse=True))
UNIT = r"(?:days?|hours?|hrs?|hari|jam)\b"

# A bigger number in front ("one hundred and five days") is not understood, so leave it alone.
BIG_NUMBER = re.compile(r"(hundred|thousand|ratus|ribu)(\s+(and|dan))?\s*$", re.IGNORECASE)


def word_to_digits(match):
    if BIG_NUMBER.search(match.string[:match.start()]):
        return match.group(0)
    word = re.sub(r"[\s-]+", " ", match.group("number").lower())
    return match.group(0).replace(match.group("number"), str(NUMBER_WORDS[word]), 1)


def normalise_question(question):
    """Return the same question with digits and with English day and hour words."""
    text = question

    # 1. Number words before a unit ("six days", "dua jam") or after "day" ("day two")
    text = re.sub(r"\b(?P<number>" + NUMBER_PATTERN + r")(?=[\s-]*" + UNIT + ")",
                  word_to_digits, text, flags=re.IGNORECASE)
    text = re.sub(r"\b(?:day|hari(?:\s+ke)?)[\s-]+(?P<number>" + NUMBER_PATTERN + r")\b(?![\s-]*" + UNIT + ")",
                  word_to_digits, text, flags=re.IGNORECASE)

    # 2. Malay time words. "hari" and "jam" only change next to a number.
    changes = [
        (r"\bsejam\b", "1 hours"),
        (r"\bsehari\b", "a day"),
        (r"\b(?:setiap|tiap|per)\s+hari\b", "each day"),
        (r"\b(\d+(?:\.\d+)?)\s*hari\b", r"\1 days"),
        (r"\b(\d+(?:\.\d+)?)\s*jam\b", r"\1 hours"),
        (r"\bhari\s+(?:ke\s*-?\s*)?(\d+)\b(?!\s*(?:hours|days))", r"day \1"),
        (r"\buntuk\b", "for"),
    ]
    for pattern, new_text in changes:
        text = re.sub(pattern, new_text, text, flags=re.IGNORECASE)
    return text
