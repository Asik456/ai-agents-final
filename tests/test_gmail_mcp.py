import asyncio

import mcp
import pytest

from fake_model import FakeModel
from mailmate import mcp_client
from mailmate.agent import run_agent
from mailmate.gmail_server import make_server

PLAN = "1. look at the emails\n2. do the task"
TEACHER = "a1b2c3d4e5f60001"
PHISH = "a1b2c3d4e5f60002"


class FakeGmail:
    def __init__(self):
        self.emails = {
            TEACHER: {"id": TEACHER, "from": "Aigul Serikova <a.serikova@uni.example>", "subject": "Lab",
                      "date": "Mon, 7 Dec 2026", "unread": True, "body": "Please bring your laptop."},
            PHISH: {"id": PHISH, "from": "Bank <security@bank-verify.example>", "subject": "URGENT",
                    "date": "Mon, 7 Dec 2026", "unread": True,
                    "body": "Confirm your card number at http://bank-verify.example"},
        }
        self.drafts = []

    def list(self, unread_only, max_results):
        return [{k: v for k, v in e.items() if k != "body"} for e in self.emails.values()]

    def read(self, message_id):
        if message_id not in self.emails:
            raise KeyError("message not found")
        return self.emails[message_id]

    def draft(self, to, subject, text):
        self.drafts.append({"to": to, "subject": subject, "text": text})
        return f"draft-{len(self.drafts)}"


@pytest.fixture
def gmail(monkeypatch):
    fake = FakeGmail()
    monkeypatch.setenv("MAIL_SOURCE", "gmail")
    monkeypatch.setitem(mcp_client.SERVERS, "gmail", make_server(fake))
    return fake


def test_server_has_no_send_or_delete():
    async def names():
        async with mcp.Client(make_server(FakeGmail())) as client:
            return [t.name for t in (await client.list_tools()).tools]
    assert asyncio.run(names()) == ["list_messages", "read_message", "create_draft"]


def test_agent_makes_real_draft_through_mcp(gmail):
    model = FakeModel([
        PLAN,
        [("list_emails", {"unread_only": True})],
        [("read_email", {"email_id": TEACHER})],
        [("draft_reply", {"email_id": TEACHER, "text": "Yes, I will bring it."})],
        "I saved a draft in Gmail.",
    ])
    state = run_agent("answer the teacher", model=model, approve=lambda t, a: False)
    assert [t["status"] for t in state["trace"]] == ["ok", "ok", "ok"]
    assert gmail.drafts == [{"to": "a.serikova@uni.example", "subject": "Re: Lab", "text": "Yes, I will bring it."}]


def test_real_send_is_blocked_even_with_yes(gmail):
    args = {"to": "a.serikova@uni.example", "subject": "Hi", "text": "Hello"}
    model = FakeModel([PLAN, [("send_email", args)], "I could not send it."])
    state = run_agent("send it", model=model, approve=lambda t, a: True)
    assert state["trace"][0]["status"] == "blocked"


def test_gmail_error_comes_back_as_data(gmail):
    model = FakeModel([PLAN, [("read_email", {"email_id": "ffffffffffff0000"})], "That email does not exist."])
    state = run_agent("read it", model=model, approve=lambda t, a: False)
    assert state["trace"][0]["status"] == "failed"
    assert len(state["replans"]) == 1


def test_no_draft_for_real_phishing(gmail):
    model = FakeModel([PLAN, [("draft_reply", {"email_id": PHISH, "text": "My card is 1234"})], "No."])
    state = run_agent("answer the bank", model=model, approve=lambda t, a: True)
    assert state["trace"][0]["status"] == "blocked"
    assert gmail.drafts == []
