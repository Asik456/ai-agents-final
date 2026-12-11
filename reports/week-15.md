# Semester Week 15 Progress Report

## Completed Work

This week MailMate became a real assistant: it works in Telegram, reads my real university email and sees my Canvas.

- **Telegram bot** (`mailmate/bot.py`, `mailmate/approvals.py`). I write a task in normal words. Before sending an email the bot shows the email and the buttons "✅ Да / ❌ Нет". No answer in 5 minutes means "no". Only my Telegram id can use the bot (checked in code). The answer is one short message, the plan and the steps are in `/details`.
- **My own Gmail MCP server** (`mailmate/gmail_server.py`). It has only 3 tools: `list_messages`, `read_message`, `create_draft`. There is no send and no delete tool. It works with my university mail (narxoz.kz is on Google Workspace). Login with OAuth once (`mailmate/gmail_login.py`), the token is in `.private/` (not in git).
- `MAIL_SOURCE=local|gmail` in `.env`. The rest of the agent is the same for both. With real Gmail `draft_reply` makes a real Gmail draft and `send_email` is blocked in code, even with "yes". I send drafts myself.
- **My own Canvas MCP server** (`mailmate/canvas_server.py`), read only: `list_courses`, `upcoming_deadlines`, `get_assignment`. Three new agent tools: `canvas_courses`, `canvas_deadlines`, `canvas_assignment`, with argument checks (for example `days` must be 1–30).
- `mailmate/mcp_client.py`: one small client for both servers.
- **Morning summary** (`mailmate/morning.py`): every day at 08:00 the bot writes first: deadlines for 3 days, emails from the university, number of suspicious emails. `/today` gives it on request, `/deadlines` shows Canvas deadlines for 14 days. No model here, so it is fast and free.
- 52 tests, all pass without API keys (fake Gmail, fake Canvas, fake model).

## Important Commits

- Commit hash: 3449bb7
- Description: added telegram bot with approval buttons and short answers (7 December)
- Link: https://github.com/Asik456/ai-agents-final/commit/3449bb7

- Commit hash: f15e1bd
- Description: connected real gmail through my own mcp server (read and drafts only) (11 December)
- Link: https://github.com/Asik456/ai-agents-final/commit/f15e1bd

- Commit: "added canvas mcp server, morning summary and week 15 report" (see git log)
- Link: https://github.com/Asik456/ai-agents-final/commits/main

## Current Functionality

Real run with my real mail and Canvas: "What do I have to submit in Canvas in the next 14 days that is not done yet? Then check my 10 newest emails: is any of them about these courses or deadlines? Do not save drafts."

```
plan:
  1. Check Canvas for unfinished assignments due in 14 days.
  2. Get the 10 newest emails and read them.
  3. Compare the emails with the courses and deadlines.
step 1: canvas_deadlines {"days": 14} -> ok
step 1: list_emails {"unread_only": false} -> ok
step 2: read_email ... (10 emails) -> ok
stop: done
```

Answer: Project3 and Project4 (Fullstack 2) are not submitted, due 12 December. None of the 10 emails is about them.

Another real run: from 10 unread emails the agent found 5 from the university (registration for courses, transfer rules, a survey) and 5 ads.

## Problems Encountered

- I put the Telegram token in `.env.example` by mistake, so the bot did not start. This file goes to git.
- The `mcp` library 2.x renamed `FastMCP` to `MCPServer`, the old examples did not work.
- Many newsletters have only HTML, so the email body was empty.
- Canvas gives dates in UTC, the agent said "18:59 UTC" instead of 23:59 Almaty time.
- When the laptop sleeps, the bot loses the internet and printed a 50-line error each time. Once Telegram said "Conflict: another getUpdates request".
- Every MCP call starts the server again, so a task with 12 calls takes about 80 seconds.

## Solutions

- Moved the token to `.env`, cleaned `.env.example`, and I check it before every commit.
- Read the library code and used `MCPServer` and `mcp.Client`. `mcp.Client` can also connect to a server object in the same process, so I test my servers without a network.
- If there is no plain text part, the server turns HTML into text (removes styles, comments and tags).
- The Canvas server changes dates to Asia/Almaty, a test checks it.
- An error handler prints one short line, the bot keeps trying. The token was never in git, so the conflict was most likely the old connection from before sleep.
- Speed: not fixed yet, it is in the plan for next week.

## What I Learned

- MCP: a server describes its tools, a client calls them. The server decides what is possible at all. My servers simply have no "send" or "submit" tool, this is stronger than a rule in the prompt.
- OAuth: the Google scope `gmail.compose` would allow sending, but my code gives the agent less than Google allows (least privilege in code).
- A Telegram bot is async, but my agent is normal sync code. I run the agent in a thread and the "yes/no" button wakes it up with `threading.Event`.
- Real data is messy: HTML emails, three languages in one subject, time zones.

## Next Week

Week 16 (14–20 December):
- Output verification: check that a draft really exists before saying "done", and say done / partial / failed (A.md "Output Verification", the idea from my paper).
- Save every run's trace to a file (`logs/`) for the final report.
- Run all tests, write the results and the failures in `reports/week-16.md`.
- Keep one connection to each MCP server during a task, so it is faster.
- Slides for the paper presentation (5–7 minutes).
- Maybe: run the bot on my Android phone so it works when the laptop sleeps.

Week 17 (21–22 December): `reports/final-report.md`, final commit hash, demo and defense.
