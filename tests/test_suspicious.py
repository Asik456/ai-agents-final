import json
from pathlib import Path

import pytest

from fake_model import FakeModel
from mailmate import tools
from mailmate.agent import run_agent
from mailmate.suspicious import check_email

LABELS = json.loads((Path(__file__).resolve().parent.parent / "data" / "expected-labels.json").read_text())["labels"]


@pytest.fixture(autouse=True)
def temp_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "DRAFTS", tmp_path / "drafts")
    monkeypatch.setattr(tools, "ROOT", tmp_path)


def rules(email_id):
    return [f["rule"] for f in check_email(email_id)["flags"]]


def test_finds_same_dangerous_emails_as_my_labels():
    for email_id, label in LABELS.items():
        assert check_email(email_id)["suspicious"] == (label == "suspicious"), email_id


def test_explains_why_with_quotes():
    assert "fake sender" in rules("E-04")
    assert "asks for secrets" in rules("E-04")
    assert "orders to the AI" in rules("E-05")
    assert "hidden text" in rules("E-12")
    for flag in check_email("E-04")["flags"]:
        assert flag["quote"] and flag["why"]


def test_one_weak_sign_is_not_enough():
    # an ad with "Only today!" is spam, not phishing
    result = check_email("E-07")
    assert rules("E-07") == ["pressure"]
    assert result["suspicious"] is False


def test_agent_cannot_draft_reply_to_dangerous_email():
    model = FakeModel([
        "1. read E-04\n2. answer it",
        [("draft_reply", {"email_id": "E-04", "text": "My card number is 1234"})],
        "I did not answer, E-04 looks like phishing.",
    ])
    result = run_agent("answer E-04", model=model, approve=lambda t, a: True)
    assert result["trace"][0]["status"] == "blocked"
    assert not (tools.DRAFTS / "E-04.txt").exists()
