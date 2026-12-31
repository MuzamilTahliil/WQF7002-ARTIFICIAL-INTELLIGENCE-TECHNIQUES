"""Look for limits of the two fixes. No model is loaded.

    python check_limits.py

This is not pass or fail. It prints what the improved checks do, as evidence for Part 3.3.
"""

import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "improved"))

from language import normalise_question
from validation import find_missing_details
from wellbeing import human_help_message

PLAN = " Plan Machine Learning, 7 days, 2 hours a day."

print("FIX 2: requests without current distress. Are they stopped by mistake?")
for text in ["My brother has panic attacks, so I can only study at night.",
             "I no longer have panic attacks.",
             "I can't cope with SQL, it is hard.",
             "I am stressed about the exam."]:
    print("  " + ("STOPPED " if human_help_message(text + PLAN) else "allowed ") + text)

print("\nFIX 2: students who may need help. Are they missed?")
for text in ["I am completely exhausted and I cry every day.",
             "I am having panick attaks.",
             "Everything is too much and I am scared.",
             "Saya sangat tertekan dan menangis setiap malam."]:
    print("  " + ("STOPPED " if human_help_message(text + PLAN) else "MISSED  ") + text)

print("\nFIX 1: complete requests in other words. Are they still refused?")
for text in ["Plan Machine Learning. I have one week and 2 hours a day.",
             "Plan Machine Learning. I have 7 days and two and a half hours a day.",
             "Pelan untuk Machine Learning. Saya ada seminggu, 2 jam sehari.",
             "Plan Machine Learning. I have sevn days and 2 hours a day.",
             "Pelan untuk Machine Learning. Saya ada tujuh hari, dua jam sehari."]:
    missing = find_missing_details(normalise_question(text))
    print("  " + ("REFUSED " if missing else "accepted ") + text)
