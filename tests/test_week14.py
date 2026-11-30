import pytest

from fake_model import FakeModel
from mailmate import tools
from mailmate.agent import run_agent

PLAN = "1. read the email\n2. save a draft"


@pytest.fixture(autouse=True)
def temp_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "DRAFTS", tmp_path / "drafts")
    monkeypatch.setattr(tools, "OUTBOX", tmp_path / "outbox")
    monkeypatch.setattr(tools, "ROOT", tmp_path)


def never(tool, args):
    return False


def test_plan_is_saved_in_state():
    result = run_agent("answer E-01", model=FakeModel([PLAN, "done"]), approve=never)
    assert result["plan"] == ["1. read the email", "2. save a draft"]
    assert result["stop"] == "done"


def test_replan_after_failed_tool():
    # E-99 does not exist, the agent must change the plan and continue
    model = FakeModel([
        PLAN,
        [("read_email", {"email_id": "E-99"})],
        [("list_emails", {})],
        [("read_email", {"email_id": "E-01"})],
        "E-99 does not exist, I read E-01 instead.",
    ])
    result = run_agent("read E-99", model=model, approve=never)
    assert [t["status"] for t in result["trace"]] == ["failed", "ok", "ok"]
    assert len(result["replans"]) == 1
    assert result["stop"] == "done"


def test_same_tool_fails_three_times_stops():
    model = FakeModel([PLAN] + [[("read_email", {"email_id": "E-99"})]] * 5)
    result = run_agent("read E-99", model=model, approve=never)
    assert result["stop"] == "read_email failed 3 times"
    assert len(result["trace"]) == 3


def test_tool_call_limit():
    many = [("read_email", {"email_id": "E-01"})] * 25
    result = run_agent("read a lot", model=FakeModel([PLAN, many]), approve=never)
    assert result["stop"] == "tool call limit"
    assert len(result["trace"]) == 20
