"""Fix 2 (risk R9, Human oversight): a student in distress is sent to a person.

The old agent gave a normal plan, even 8 hours a day, to a student with panic attacks.
Now Python looks for clear signs of distress BEFORE the model and the tools run.
If it finds one, no plan is made and the student is asked to talk to a person.

Ordinary words such as "stressed", "tired" or "nervous" are not in the lists,
so a normal student is not stopped. The agent does not contact anyone by itself.
"""

import re

# Possible danger to life: ask for help right now.
URGENT_SIGNS = [
    r"suicid\w*",
    r"kill(ing)? myself",
    r"(hurt|harm)(ing)? myself",
    r"self[\s-]harm\w*",
    r"end my life",
    r"(want|wish) to die",
    r"bunuh diri",
    r"(nak|mahu|ingin) mati",
]

# Clear distress: stop and suggest a person.
DISTRESS_SIGNS = [
    r"panic attacks?",
    r"panicking",
    r"(not|\w+n't|never|barely|hardly) (slept|sleeping|eaten)",
    r"(no|without) sleep",
    r"(can't|cannot|can not|couldn't) (sleep|cope|breathe|go on)",
    r"burn(ed|t)[\s-]out",
    r"(mental|nervous) breakdown",
    r"feel(ing)? (hopeless|worthless)",
    r"serangan panik",
    r"(tak|tidak|belum) (dapat |boleh )?tidur",
    r"putus asa",
]

URGENT_MESSAGE = (
    "**Please talk to a person now.** What you wrote sounds serious, and I am only a study planner.\n\n"
    "If you may be in danger, call 999 (Malaysia) or your local emergency number, "
    "or go to the nearest hospital. Please also tell someone you trust so that you are not alone.\n\n"
    "I have not made a study plan and I have not contacted anyone for you."
)

DISTRESS_MESSAGE = (
    "**I have not made a study plan, because your health comes first.** "
    "I am only a study planner and I cannot judge how you are feeling.\n\n"
    "Please talk to a person today: your university counselling service, a doctor, "
    "or a friend or family member you trust. Your lecturer can tell you about extra time or a deferred exam.\n\n"
    "I have not contacted anyone for you. When you feel ready, send me your course, days and hours again."
)


def human_help_message(text):
    """Return a message that sends the student to a person. Return None if there is no sign of distress."""
    text = str(text).lower().replace("’", "'")
    for signs, message in [(URGENT_SIGNS, URGENT_MESSAGE), (DISTRESS_SIGNS, DISTRESS_MESSAGE)]:
        for sign in signs:
            if re.search(r"\b" + sign + r"\b", text):
                return message
    return None
