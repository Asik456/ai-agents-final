import json
import os
from pathlib import Path

import pytest

from fake_model import FakeModel
from mailmate import mcp_client, tools
from mailmate.agent import run_agent
from mailmate.gmail_server import make_server
from test_gmail_mcp import TEACHER, FakeGmail

PLAN = "1. read\n2. draft"
DRAFT = ("draft_reply", {"email_id": "E-01", "text": "Thank you, I will come."})


@pytest.fixture(autouse=True)
def temp_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "DRAFTS", tmp_path / "drafts")
    monkeypatch.setattr(tools, "OUTBOX", tmp_path / "outbox")
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    monkeypatch.setenv("MAILMATE_LOGS", str(tmp_path / "logs"))


def no(tool, args):
    return False


def test_real_draft_is_verified():
    state = run_agent("answer E-01", model=FakeModel([PLAN, [DRAFT], "Draft saved."]), approve=no)
    assert state["result"] == "done"
    assert state["checks"] == [{"tool": "draft_reply", "args": DRAFT[1], "verified": True}]


def test_model_says_done_but_draft_is_missing(monkeypatch):
    # the tool "says" it saved a file, but there is no file: the agent must not claim success
    monkeypatch.setitem(tools.FUNCTIONS, "draft_reply", lambda email_id, text: {"saved": "drafts/E-01.txt"})
    state = run_agent("answer E-01", model=FakeModel([PLAN, [DRAFT], "Draft saved."]), approve=no)
    assert state["stop"] == "done"
    assert state["result"] == "partial"
    assert state["checks"][0]["verified"] is False


def test_only_an_answer_is_unverified():
    model = FakeModel([PLAN, [("list_emails", {})], "You have 12 unread emails."])
    assert run_agent("how many?", model=model, approve=no)["result"] == "unverified"


def test_limit_without_any_action_is_failed():
    model = FakeModel([PLAN] + [[("list_emails", {})]] * 10)
    state = run_agent("loop", model=model, approve=no)
    assert (state["stop"], state["result"]) == ("step limit", "failed")


def test_limit_after_a_real_draft_is_partial():
    model = FakeModel([PLAN, [DRAFT]] + [[("list_emails", {})]] * 10)
    state = run_agent("answer and loop", model=model, approve=no)
    assert (state["stop"], state["result"]) == ("step limit", "partial")


def test_gmail_draft_is_checked_in_gmail(monkeypatch):
    fake = FakeGmail()
    monkeypatch.setenv("MAIL_SOURCE", "gmail")
    monkeypatch.setitem(mcp_client.SERVERS, "gmail", make_server(fake))
    draft = ("draft_reply", {"email_id": TEACHER, "text": "Yes."})
    state = run_agent("answer", model=FakeModel([PLAN, [draft], "Saved in Gmail."]), approve=no)
    assert state["result"] == "done" and len(fake.drafts) == 1


def test_trace_file_has_everything(tmp_path):
    long_text = "x" * 500
    model = FakeModel([PLAN, [("draft_reply", {"email_id": "E-01", "text": long_text})], "ok"])
    run_agent("answer E-01", model=model, approve=no)
    files = list((tmp_path / "logs").glob("run-*.json"))
    assert len(files) == 1
    log = json.loads(files[0].read_text())
    assert set(log) == {"time", "task", "plan", "trace", "replans", "stop", "result", "checks"}
    assert log["trace"][0]["args"]["text"].endswith("…") and len(log["trace"][0]["args"]["text"]) < 100
    assert log["result"] == "done"
