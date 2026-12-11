import threading

import pytest

from fake_model import FakeModel
from mailmate import tools
from mailmate.agent import run_agent
from mailmate.approvals import Approvals, format_answer, format_approval, format_details, is_allowed, to_html


@pytest.fixture(autouse=True)
def temp_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "OUTBOX", tmp_path / "outbox")
    monkeypatch.setattr(tools, "ROOT", tmp_path)


def test_only_owner_can_use_bot():
    assert is_allowed(12345, "12345")
    assert not is_allowed(999, "12345")
    assert not is_allowed(12345, None)  # no owner in .env -> nobody


def test_button_yes_unblocks_waiting_agent():
    approvals = Approvals()
    key = approvals.new()
    threading.Timer(0.05, approvals.answer, args=(key, True)).start()
    assert approvals.wait(key, timeout=2) is True


def test_no_answer_means_no():
    approvals = Approvals()
    key = approvals.new()
    assert approvals.wait(key, timeout=0.05) is False
    # a late click does nothing
    assert approvals.answer(key, True) is False


def test_send_from_bot_waits_for_button():
    approvals = Approvals()
    asked = []

    def approve(tool, args):
        key = approvals.new()
        asked.append(tool)
        approvals.answer(key, False)  # the user presses "No"
        return approvals.wait(key, timeout=1)

    args = {"to": "a.serikova@uni.example", "subject": "Hi", "text": "Hello"}
    model = FakeModel(["1. send the email", [("send_email", args)], "Not sent."])
    state = run_agent("send hi to my teacher", model=model, approve=approve)
    assert asked == ["send_email"]
    assert state["trace"][0]["status"] == "rejected"
    assert not (tools.OUTBOX / "sent.json").exists()
    assert "send_email -> rejected" in format_details(state)
    assert format_answer(state) == "Not sent."  # the user sees only the answer


def test_markdown_becomes_clean_telegram_text():
    text = to_html("### Important\n**HW7** is due\n- one\n* two\n\n\n\n<script>")
    assert text == "<b>Important</b>\n<b>HW7</b> is due\n• one\n• two\n\n&lt;script&gt;"


def test_stop_reason_is_shown_in_simple_words():
    state = {"stop": "step limit", "answer": None}
    assert "слишком много шагов" in format_answer(state)


def test_approval_shows_email_not_json():
    text = format_approval("send_email", {"to": "a@b.kz", "subject": "Hi", "text": "Hello <3"})
    assert "Кому: a@b.kz" in text and "Hello &lt;3" in text and "{" not in text


def test_partial_result_is_shown():
    state = {"stop": "done", "result": "partial", "answer": "Draft saved.",
             "checks": [{"tool": "draft_reply", "verified": False}], "plan": [], "trace": []}
    assert format_answer(state).startswith("⚠️ Проверка")
    assert "draft_reply -> NOT FOUND" in format_details(state)
