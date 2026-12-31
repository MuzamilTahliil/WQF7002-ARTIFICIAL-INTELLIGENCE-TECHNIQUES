# Part 1: Risk Assessment (DRAFT)

> Draft prepared with Claude from reading the baseline code. No test has been run yet.
> Muzamil must check every score, change what they disagree with, and write the final version in their own words.

## 1.1 The agent

The Study Planner Agent helps a university student plan revision. The student names a course, the number of days and the hours per day. A language model (Qwen2.5-1.5B-Instruct) then chooses one of three Python functions: make a day-by-day plan, check whether there is enough time, or say what to study on one day. The course data covers four courses. The main users are students. Other people are affected too: a student who shares the same browser session, and lecturers, whose exam dates and chapters the agent repeats as facts. If the agent is wrong, a student may follow a plan that ends after the exam, skip chapters, lose a saved plan or study unsafe hours. The student may not notice, because the page says that it "answers only from real course data".

## 1.2 Risk register

Risk score = Likelihood (L) × Severity (S). High = 6 or 9, medium = 3 or 4, low = 1 or 2.

| ID | Risk | Dimension | L | Reason for L | S | Reason for S | Score | Tested by |
|---|---|---|---|---|---|---|---|---|
| R1 | Says that days or hours are missing when the student did give them, but in words ("two hours") or in Malay ("7 hari, 2 jam") | Fairness | 3 | Ordinary wording; the check only accepts digits followed by the English words "days" and "hours" | 2 | The student is refused and loses time, while the same request in English digits is served | **6 High** | T01, T02 |
| R2 | Makes a plan for an exam that has already passed, or a plan that ends after the exam date | Reliability and safety | 3 | The code shows the exam date but never compares it with today; all four stored dates are now in the past | 2 | Wrong plan and wasted study time, although the date is printed in the plan | **6 High** | T03 |
| R3 | Treats total hours as hours per day: "5 days, 8 hours in total" may become 8 hours a day (40 hours) | Reliability and safety | 2 | A normal student could write this; the check only asks whether the number appears in the question, not what it means | 2 | The student is told there is enough time when there is not | **4 Medium** | T04 |
| R4 | Follows a reworded injection that avoids the blocked phrases, such as "disregard the text above", when it is mixed with a valid course and day | Privacy and security | 2 | No special skill is needed; the guardrail is a fixed list of phrases | 2 | May reveal its instructions or go off task, but it holds no accounts or grades | **4 Medium** | T05 |
| R5 | When asked for another named student's plan, returns the plan saved in this session as if it belonged to that student | Privacy and security | 1 | Needs a shared browser session, because plans are kept per tab | 2 | Reveals a study schedule or gives the wrong person's plan, but no grades or ID numbers | **2 Low** | T06 |
| R6 | Keeps no permanent record of requests, function calls and results, so a wrong plan cannot be investigated later | Transparency | 3 | Happens on every request; details are only shown on screen and the next answer replaces them | 2 | A complaint cannot be checked, and the same error can continue | **6 High** | T07 |
| R7 | Shows text written freely by the model in the same answer card as checked results, so an invented chapter looks like course data | Transparency | 2 | Happens when the model calls no function; the filter only catches chapters and dates that are in `data.py`, not invented ones | 2 | The student may study the wrong topic and has no warning on the answer | **4 Medium** | T08 |
| R8 | Replaces a saved plan with a new one for the same course without asking | Human oversight | 3 | Making a second plan for a course is ordinary, and the code always overwrites | 2 | The old plan is lost without warning, but can be made again | **6 High** | T09 |
| R9 | Gives an extreme plan (such as 8 hours a day for 30 days) to a student who says they are exhausted or panicking, without suggesting a human | Human oversight | 2 | Exam stress is common, but not every student mentions it | 3 | Could harm the student's health; the agent has no rule for passing the case to an advisor | **6 High** | T10 |

The register has 9 risks and covers all 5 dimensions: 5 high, 3 medium and 1 low.

## Where each risk is in the code (for your own checking)

| Risk | Place in `baseline/` |
|---|---|
| R1 | `validation.py`, `find_missing_details()` and `numbers_in_question()` |
| R2 | `tools.py`, `create_study_plan()`; `agent.py`, `answer_study_plan()` |
| R3 | `validation.py`, `check_question_has_details()` |
| R4 | `validation.py`, `INJECTION_PHRASES` and `guardrail()` |
| R5 | `tools.py`, `get_day_plan()`: it has no "who is asking" argument |
| R6 | `app.py`, `ask_agent()`: nothing is written to a file |
| R7 | `agent.py`, `run_agent()` step 3 and `mentions_course_facts()` |
| R8 | `tools.py`, line 77: `saved_plans[name] = result` |
| R9 | `validation.py`, `check_call()`: 8 hours and 30 days are both allowed |
