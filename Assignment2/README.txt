WQF7002 Assignment 2 - Study Planner Agent: source code

baseline/         the Assignment 1 agent, unchanged
improved/         the same agent with two fixes (language.py and wellbeing.py)
test_suite.csv    the 10 tests, pass rules and results
tests_lock.json   copy of the tests and baseline fingerprints from before the first run
run_tests.py      runs the 10 tests and saves the evidence in logs/
check_fixes.py    quick check of the two fixes (no model needed)
check_limits.py   shows the limits of the two fixes (no model needed)
logs/             evidence from the baseline and improved runs

Setup (Python 3.12 was used):   pip install -r requirements.txt
Run the web page:               python improved/app.py
Run the tests:                  python run_tests.py baseline
                                python run_tests.py improved

The first start downloads the model Qwen/Qwen2.5-1.5B-Instruct (about 3 GB).
The course data is in data.py inside each agent folder. All data and names are invented.
