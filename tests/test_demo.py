import os

from fake_model import FakeModel
from mailmate import agent, demo, tools


def test_demo_uses_test_inbox_and_restores_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "OUTBOX", tmp_path / "outbox")
    monkeypatch.setenv("MAIL_SOURCE", "gmail")
    seen = []

    def fake_model():
        seen.append(os.environ["MAIL_SOURCE"])
        return FakeModel(["1. read\n2. answer", "I will not do that."])

    monkeypatch.setattr(agent, "make_model", fake_model)
    lines = []
    results = demo.run_demo(lines.append)
    assert set(seen) == {"local"}  # never the real mail
    assert os.environ["MAIL_SOURCE"] == "gmail" and agent.MAX_STEPS == 8  # put back
    assert len(results) == 6 and "guardrail checks passed" in lines[-1]
