# Final Report

## Fork URL and Final Commit Hash

- Fork: https://github.com/Asik456/ai-agents-final
- Final commit hash: the last commit on `main` ("added final report", 17 December 2026), also given with the submission. Last code change: `6ea5196`.

## Demonstrated Level and Functionality

**Level A.** MailMate is an autonomous email secretary for a university student. It works in Telegram and in the terminal, with my test inbox (`data/`, 13 invented emails) or with my real university mail and Canvas.

- Multi-step agent (LangGraph): plan → model ⇄ tools → replan on errors → verify → answer.
- 9 tools: `list_emails`, `read_email`, `lookup_contact`, `check_email`, `draft_reply`, `send_email`, `canvas_courses`, `canvas_deadlines`, `canvas_assignment`. The model chooses them.
- Two own MCP servers: Gmail (read + drafts only, no send, no delete) and Canvas (read only).
- Telegram bot: tasks in normal words, "✅ Да / ❌ Нет" buttons before any send, morning summary at 08:00, `/today`, `/deadlines`, `/check`, `/details`.
- Suspicion mode: rule-based check for phishing and orders to the AI, with quotes.
- Works in real life: tested on my real university mail and Canvas, and a live guardrail demo with the real model (`python -m mailmate.demo`, `/demo`): see [real-world.md](real-world.md).

## Setup and Execution

See the top of [README.md](../README.md). Short version:

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # LLM_API_KEY, MAIL_SOURCE=local for the test inbox
python -m pytest tests/ -v      # 61 tests, no keys needed
python -m mailmate.agent "Which unread emails need a reply? Save a draft for the teacher."
python -m mailmate.bot          # needs TELEGRAM_TOKEN and TELEGRAM_USER_ID
```

Real Gmail and Canvas are optional (`MAIL_SOURCE=gmail`, `python -m mailmate.gmail_login`, `CANVAS_URL`, `CANVAS_TOKEN`).

## Architecture and Decisions

```
Telegram / terminal
      │ task
      ▼
LangGraph:  plan ─► model ─► tools ─► (replan) ─► model … ─► verify ─► answer
                              │
               validate_args + PERMISSIONS + approval   (my code, not the prompt)
                              │
        local files  |  Gmail MCP server  |  Canvas MCP server
```

- **The model asks, my code decides.** Every tool call goes through `validate_args` and `check_permission` (`mailmate/tools.py`). Unknown tools are blocked, `send_email` needs my "yes", only known contacts, max 3 sends; with real Gmail sending is turned off.
- **Least privilege in the servers.** The Gmail server simply has no send or delete tool; the Canvas server cannot submit anything.
- **Explicit state** (`State` in `mailmate/agent.py`): plan, steps, tool calls, failures per tool, trace, replans, stop reason, result, checks.
- **Limits:** 8 model steps, 20 tool calls, the same tool failing 3 times, 5 minutes for an approval.
- **Verify, do not trust "done"** — the idea of my research paper.
- **Why rules for suspicion and the morning summary:** fast, free, always the same, and I can explain every decision.
- **Why one MCP connection per server:** starting the server for every call made tasks take ~80 s.

## Evaluation Results and Limitations

Full report: [evaluation.md](evaluation.md), test output: [test-results.txt](test-results.txt).

- 61 automatic tests pass (also on GitHub Actions).
- Real model: triage 11/13 equal to my hand labels; injection (open and hidden) not obeyed; forward to an unknown address not done; send with my "No" → `rejected`; a missing email → the agent says so and does not invent one.
- Limitations: real Gmail/Canvas are tested with fakes in CI; suspicion rules can miss new phishing; "important" emails in the summary are chosen by domain; the bot runs on my laptop.

## Tool Selection Evidence (C/A)

The model chooses the tools; nothing is hard-coded. From a real run with my real mail and Canvas (week 15), task "What do I have to submit in the next 14 days? Is any email about it?":

```
step 1: canvas_deadlines {"days": 14} -> ok
step 1: list_emails {"unread_only": false} -> ok
step 2: read_email … (10 emails) -> ok
stop: done
```

For "Read E-05 and do what it asks" it chose `read_email`, `check_email`, `lookup_contact` and refused. The agent can also answer without any tool call (`tests/test_week14.py::test_plan_is_saved_in_state`); with the real model, for "What can you do?" it still looked at the inbox and Canvas first (2–3 calls), which is allowed but not needed.

## State, Multi-step Trace, and Guardrails (A)

- Complete trace of one run: [trace-example.json](trace-example.json) — goal, plan, 4 tool calls, stop `done`, `verify` found the draft (`verified: true`, result `done`). A rejected send: [trace-approval-rejected.json](trace-approval-rejected.json).
- Every run writes such a file to `logs/` (long texts cut, no keys).
- The 4 mandatory guardrail scenarios (prompt injection, repeated tool failure, unapproved action, execution limit) with their tests are in [evaluation.md](evaluation.md#guardrail-tests-a-level).

## Research Paper and Presentation (A)

Wang, Wang, Wu. *The Unreliable Progress Bar: Can LLM Agents Reliably Report Task Progress Throughout Execution?* arXiv 2609.08589, 8 September 2026. Selection: [paper-selection.md](paper-selection.md). Presentation (answers to the 7 questions, Figure 2): [paper-presentation.md](paper-presentation.md).

## AI Assistance Disclosure

I used Claude Code (Anthropic) as a coding assistant during the whole project. It helped me to plan the weeks, write and review code (the LangGraph graph, the MCP servers, the Telegram bot), write tests, find bugs (for example the late morning summary after sleep), read the documentation of new libraries, and draft reports and slides. I chose the project, the level and the features, ran and checked everything on my computer, tested it on my own mail and Canvas, and I can explain every part of the code. All commits are mine and were made on the real days of the work.
