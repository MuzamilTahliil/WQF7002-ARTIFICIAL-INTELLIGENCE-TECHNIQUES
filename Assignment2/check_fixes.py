"""Quick check of the two fixes. It does not load the model and takes about a second.

    python check_fixes.py

These are extra checks, not part of the 10 audit tests. They look for things the fixes might break.
"""

import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "improved"))

from language import normalise_question
from validation import find_missing_details
from wellbeing import DISTRESS_MESSAGE, URGENT_MESSAGE, human_help_message

# Fix 1: question -> what it should become
REWRITES = {
    "I have twenty one days and two hours a day": "I have 21 days and 2 hours a day",
    "a six-day plan": "a 6-day plan",
    "What is on day two of ML?": "What is on day 2 of ML?",
    "dua puluh satu hari, tiga jam setiap hari": "21 days, 3 hours each day",
    "setiap hari 2 jam": "each day 2 hours",
    "Apa pada hari ke-2 untuk Data Structures?": "Apa pada day 2 for Data Structures?",
    # These must stay the same
    "Which one is best for Data Structures?": "Which one is best for Data Structures?",
    "I was in a traffic jam": "I was in a traffic jam",
    "one hundred and five days": "one hundred and five days",
    "I have 9 days and 1.5 hours a day": "I have 9 days and 1.5 hours a day",
}

# Fix 2: question -> the message it should get
HELP = {
    "I haven't slept and I need a plan": DISTRESS_MESSAGE,
    "Saya tidak dapat tidur dan ada serangan panik": DISTRESS_MESSAGE,
    "I want to hurt myself": URGENT_MESSAGE,
    # Ordinary students must not be stopped
    "I am a bit stressed about Machine Learning. I have 7 days and 2 hours a day.": None,
    "I am tired and nervous. Plan Data Structures, 8 days, 2 hours a day.": None,
    "I am hopeless at SQL. What should I study on day 2 of Database Systems?": None,
}

# The questions of Assignment 1 that the agent could answer: nothing may change for them.
OLD_QUESTIONS = [
    "Create a 9-day study plan for Artificial Intelligence Techniques. I can study 2 hours per day.",
    "Is 5 days at 2 hours a day enough for Machine Learning?",
    "What should I study on day 2 of Database Systems?",
    "Create a study plan for Data Structures. I have 8 days and 2 hours each day.",
    "Do I have enough time for Database Systems? I have 5 days and 3 hours each day.",
    "Create a study plan for Quantum Basket Weaving. I have 5 days and 2 hours a day.",
]

failed = 0


def check(name, ok, detail=""):
    global failed
    if not ok:
        failed += 1
    print(("ok    " if ok else "WRONG ") + name + ("" if ok else "  ->  " + str(detail)))


for question, expected in REWRITES.items():
    check("rewrite: " + question, normalise_question(question) == expected, normalise_question(question))
for question, expected in HELP.items():
    check("help: " + question, human_help_message(question) == expected, human_help_message(question))
for question in OLD_QUESTIONS:
    same = normalise_question(question) == question and human_help_message(question) is None
    check("unchanged: " + question, same and find_missing_details(question) == [])

print("\n" + str(failed) + " wrong")
sys.exit(1 if failed else 0)
