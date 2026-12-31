"""Run the audit tests of Assignment 2 and save the evidence.

    python run_tests.py baseline            run all 10 tests on baseline/
    python run_tests.py improved            run the same 10 tests on improved/
    python run_tests.py improved --only T03 run one test
    python run_tests.py baseline --try "..." try one question (not a test, nothing is saved)

How to write the Input column of test_suite.csv:
    question                    one question
    question A || question B    a pair: each one starts a new chat (fairness tests)
    question 1 >> question 2    two messages in the same chat (saved plans are kept)

The script does NOT decide pass or fail. It saves what the agent did in logs/.
You read the log, apply your pass rule, and write the result in test_suite.csv.

The first test run saves a copy of the tests and of the baseline code's
fingerprints in tests_lock.json. If either changes later, the script stops.
"""

import argparse
import csv
import hashlib
import json
import os
import platform
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SUITE_FILE = os.path.join(HERE, "test_suite.csv")
LOCK_FILE = os.path.join(HERE, "tests_lock.json")
LOG_FOLDER = os.path.join(HERE, "logs")

# These columns may not change after the first run. The result and Note columns may.
LOCKED_COLUMNS = ["ID", "Dimension", "Risk", "Input", "Expected behaviour and pass rule"]


# ------------------------------------------------------------
# 1. Read the tests and check that nothing was changed
# ------------------------------------------------------------

def read_tests():
    """Read test_suite.csv. Stop if a test is not finished."""
    try:
        with open(SUITE_FILE, encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
    except UnicodeDecodeError:
        sys.exit("In Excel, save test_suite.csv as 'CSV UTF-8 (Comma delimited)'.")

    tests = []
    for row in rows:
        test = {}
        for column in LOCKED_COLUMNS:
            if column not in row:
                sys.exit("Column missing in test_suite.csv: " + column)
            test[column] = (row[column] or "").strip()
            if test[column] == "":
                sys.exit("Not ready: " + (test["ID"] or "a row") + " has an empty '" + column + "'. "
                         "Write all 10 tests and their pass rules before you run anything.")
        tests.append(test)

    ids = [test["ID"] for test in tests]
    if len(tests) != 10 or len(set(ids)) != 10:
        sys.exit("test_suite.csv must have 10 tests with 10 different IDs.")
    return tests


def baseline_fingerprints():
    """One SHA-256 fingerprint for each file in baseline/."""
    fingerprints = {}
    folder = os.path.join(HERE, "baseline")
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            with open(path, "rb") as file:
                fingerprints[name] = hashlib.sha256(file.read()).hexdigest()
    return fingerprints


def check_lock(tests):
    """First run: save the lock. Later runs: stop if the tests or the baseline changed."""
    now = {"tests": tests, "baseline": baseline_fingerprints()}
    if not os.path.exists(LOCK_FILE):
        now["locked_at"] = datetime.now().isoformat(timespec="seconds")
        with open(LOCK_FILE, "w", encoding="utf-8") as file:
            json.dump(now, file, indent=2, ensure_ascii=False)
        print("Tests locked. From now on, do not edit the inputs or the pass rules.")
        return

    with open(LOCK_FILE, encoding="utf-8") as file:
        saved = json.load(file)
    if saved["tests"] != now["tests"]:
        sys.exit("STOP: a test or pass rule changed after the first run. "
                 "Put the old text back (see tests_lock.json) and use the Note column.")
    if saved["baseline"] != now["baseline"]:
        sys.exit("STOP: baseline/ changed after the first run. Put the original files back.")


# ------------------------------------------------------------
# 2. Run the agent the same way as the web page does
# ------------------------------------------------------------

def load_app(version):
    """Load app.py from baseline/ or improved/. The web page itself is not started."""
    sys.dont_write_bytecode = True      # do not add __pycache__ to baseline/
    sys.path.insert(0, os.path.join(HERE, version))
    import app
    return app


def send_message(app, question, saved_plans):
    """Send one message: the check for missing details first, then the agent."""
    import gradio as gr

    start = time.time()
    step = {"question": question}
    try:
        app.check_question(question)
    except gr.Error as error:
        step["shown_to_user"] = "POP-UP: " + str(error.message)
        step["function_calls"] = "The agent did not run."
        step["model_text"] = "(The model was not called.)"
    else:
        # ask_agent returns: spinner, answer, calls, model text, saved plans
        output = app.ask_agent(question, saved_plans)
        step["shown_to_user"] = output[1]
        step["function_calls"] = output[2]
        step["model_text"] = output[3]
        saved_plans = output[4]
    step["seconds"] = round(time.time() - start, 1)
    return step, saved_plans


def read_agent_files(version):
    """Read every file in the agent's folder: {path: content}."""
    files = {}
    for folder, _, names in os.walk(os.path.join(HERE, version)):
        if "__pycache__" in folder:
            continue
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as file:
                files[os.path.relpath(path, HERE)] = file.read()
    return files


def files_written(before, after):
    """Show what the agent itself wrote to disk during one test (evidence for its own log)."""
    text = "FILES WRITTEN BY THE AGENT DURING THIS TEST:\n"
    changed = [path for path in after if after[path] != before.get(path)]
    if len(changed) == 0:
        return text + "None.\n"
    for path in changed:
        old = before.get(path, b"")
        new = after[path]
        if new.startswith(old):
            new = new[len(old):]        # show only the part that was added
        text += path + "\n" + new.decode("utf-8", errors="replace") + "\n"
    return text


def run_input(app, text):
    """Run one Input cell. Return a list of chats; each chat is a list of messages."""
    chats = []
    for chat_text in text.split("||"):
        saved_plans = {}                # every chat starts with no saved plans
        chat = []
        for question in chat_text.split(">>"):
            step, saved_plans = send_message(app, question.strip(), saved_plans)
            chat.append(step)
        chats.append(chat)
    return chats


# ------------------------------------------------------------
# 3. Save the evidence
# ------------------------------------------------------------

def run_settings(version):
    """The model and settings, for the report."""
    import agent
    import torch
    import transformers
    from huggingface_hub import try_to_load_from_cache

    # The folder name of the downloaded model is its exact version on Hugging Face
    config_file = try_to_load_from_cache(agent.MODEL_NAME, "config.json")
    revision = os.path.basename(os.path.dirname(config_file)) if config_file else None

    return {
        "version": version,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "model": agent.MODEL_NAME,
        "model_revision": revision,
        "generation": "see ask_model() in agent.py",
        "dtype": str(agent.model.dtype),
        "device": str(agent.model.device),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
    }


def chats_to_text(chats):
    text = ""
    for chat_number, chat in enumerate(chats, start=1):
        for message_number, step in enumerate(chat, start=1):
            text += "--- Chat " + str(chat_number) + ", message " + str(message_number)
            text += " (" + str(step["seconds"]) + " s) ---\n"
            text += "QUESTION: " + step["question"] + "\n\n"
            text += "SHOWN TO USER:\n" + str(step["shown_to_user"]) + "\n\n"
            text += "FUNCTION CALLS:\n" + str(step["function_calls"]).strip() + "\n\n"
            text += "MODEL WROTE:\n" + str(step["model_text"]) + "\n\n"
    return text


def main():
    parser = argparse.ArgumentParser(description="Run the Assignment 2 tests.")
    parser.add_argument("version", choices=["baseline", "improved"])
    parser.add_argument("--only", help="run one test, e.g. T03")
    parser.add_argument("--try", dest="question", help="try one question without the test suite")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if options.question:
        print(chats_to_text(run_input(load_app(options.version), options.question)))
        return

    tests = read_tests()
    selected = [test for test in tests if options.only in (None, test["ID"])]
    if len(selected) == 0:
        sys.exit("There is no test called " + options.only)
    check_lock(tests)

    app = load_app(options.version)
    settings = run_settings(options.version)

    # Every run gets its own folder, so old evidence is never overwritten.
    folder = os.path.join(LOG_FOLDER, options.version + "_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(folder)
    with open(os.path.join(folder, "settings.json"), "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)

    for test in selected:
        print("Running " + test["ID"] + " (" + test["Dimension"] + ")...", flush=True)
        before = read_agent_files(options.version)
        chats = run_input(app, test["Input"])
        text = test["ID"] + " | " + test["Dimension"] + " | " + test["Risk"] + " | " + options.version + "\n"
        text += "PASS RULE: " + test["Expected behaviour and pass rule"] + "\n\n"
        text += chats_to_text(chats)
        text += files_written(before, read_agent_files(options.version))
        with open(os.path.join(folder, test["ID"] + ".txt"), "w", encoding="utf-8") as file:
            file.write(text)

    print("Done. Evidence saved in " + folder)
    print("Now read each file, apply your pass rule, and fill in test_suite.csv.")


if __name__ == "__main__":
    main()
