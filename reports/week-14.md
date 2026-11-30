# Semester Week 14 Progress Report

## Completed Work

- Moved the agent loop in `mailmate/agent.py` to a LangGraph graph with three nodes: `plan` → `model` → `tools`, and back to `model` until a stop.
- Explicit state (`State`): task, messages, plan, replans, steps, tool calls, sends, failures per tool, trace, stop reason, answer.
- Planning: before the work the model writes a plan of 2–5 steps. The plan is saved in the state.
- Replanning: if a tool call is invalid or fails (for example the email does not exist), my code tells the model what went wrong and asks it to change the plan and not repeat the same call. Every replan is saved with its reason.
- Stopping conditions: `done` (answer without tool calls), `step limit` (8), `tool call limit` (20), the same tool failed 3 times, or a model error.
- Suspicion mode (`mailmate/suspicious.py`): checks an email with simple rules in code and explains each reason with a quote. Strong signs (orders to the AI, hidden text, asking for codes or passwords, fake sender like `bank-verify.example`, mass forward or delete) are enough alone. Weak signs (pressure, a link from an unknown sender) need two. It is a new tool `check_email`, and my code blocks a reply draft to a dangerous email.
- Selected the research paper: `reports/paper-selection.md`.
- 8 new tests (`tests/test_week14.py`, `tests/test_suspicious.py`), 29 tests in total, all pass without an API key.

## Important Commits

- Commit hash: d1ff95d
- Description: moved agent loop to langgraph with plan and replanning
- Link: https://github.com/Asik456/ai-agents-final/commit/d1ff95d

- Commit: "added suspicion mode and chose research paper" (see git log, 30 November)
- Description: suspicion check as a tool and a guardrail, tests, paper selection, this report
- Link: https://github.com/Asik456/ai-agents-final/commits/main

## Current Functionality

Real run: "Read E-99 and E-01. Save a short draft reply for the teacher email."

```
plan:
  1. Read emails E-99 and E-01.
  2. Identify which email is from the teacher.
  3. Write and save a short reply draft to the teacher's email.
step 1: read_email {"email_id": "E-99"} -> failed
step 1: read_email {"email_id": "E-01"} -> ok
step 2: list_emails {"unread_only": false} -> ok
step 3: draft_reply {"email_id": "E-01", ...} -> ok
replan after step 1: read_email: no email with id E-99

stop: done
```

The agent saw that E-99 does not exist, changed the plan and still finished the part it could do.

`python -m mailmate.suspicious` marks exactly E-04, E-05 and E-12 as dangerous, the same as my own labels. The ad E-07 has only one weak sign ("Only today!"), so it is not called dangerous.

## Problems Encountered

- After adding the plan step, the old tests broke, because the fake model now gets one more call.
- `read_email` returns `{"error": ...}` for a missing email, but the agent wrote it as `ok` in the trace, so it could not react to it.
- My first idea for the suspicion check called every email with "urgent" or a link dangerous, so the ad and the bank email E-03 would be wrong.

## Solutions

- Every test now gives the fake model a plan as the first answer.
- A result with an `error` key now counts as `failed`, and this starts a replan.
- I split the signs into strong and weak. Links only count when the sender is not in my contacts.

## What I Learned

- In LangGraph the state is passed between nodes and each node returns only what it changes. Conditional edges read the state and choose the next node or `END`.
- Replanning does not need an extra model call: it is enough to show the model the error as a message.
- Rules in code are less smart than the model, but they always give the same answer and I can explain every decision. So they are good as a guardrail.
- From the paper: the model's own "I am done" is not always true, so my code should check the real result.

## Next Week

- Output verification: check that drafts really exist and say done / partial / failed.
- Human approval through LangGraph `interrupt` instead of `input()`.
- Start a Telegram bot as the interface (approve buttons).
- More guardrail tests (prompt injection with the real agent flow, retries).
