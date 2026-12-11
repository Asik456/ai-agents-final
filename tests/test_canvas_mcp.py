import asyncio
from datetime import datetime, timezone

import mcp
import pytest

from fake_model import FakeModel
from mailmate import mcp_client
from mailmate.agent import run_agent
from mailmate.canvas_server import deadlines, make_server

NOW = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
PLAN = "1. look at Canvas\n2. answer"


class FakeCanvas:
    def __init__(self, broken=False):
        self.broken = broken

    def courses(self):
        if self.broken:
            raise RuntimeError("Canvas token is wrong or expired")
        return [{"id": 1, "name": "Artificial Intelligence"}, {"id": 2, "name": "Marketing"}]

    def assignments(self, course_id):
        return {
            1: [{"id": 11, "name": "Final project", "due_at": "2026-12-22T18:59:00Z", "submission": {"workflow_state": "unsubmitted"}},
                {"id": 12, "name": "HW7", "due_at": "2026-12-08T18:59:00Z", "submission": {"workflow_state": "submitted"}}],
            2: [{"id": 21, "name": "Essay", "due_at": "2026-12-10T18:59:00Z"},
                {"id": 22, "name": "No date", "due_at": None},
                {"id": 23, "name": "Old", "due_at": "2026-12-01T18:59:00Z"}],
        }[course_id]

    def assignment(self, course_id, assignment_id):
        return {"name": "Essay", "due_at": "2026-12-10T18:59:00Z", "points_possible": 20,
                "description": "<p>Write <b>500 words</b></p>", "submission": None}


def test_server_is_read_only():
    async def names():
        async with mcp.Client(make_server(FakeCanvas())) as client:
            return [t.name for t in (await client.list_tools()).tools]
    assert asyncio.run(names()) == ["list_courses", "upcoming_deadlines", "get_assignment"]


def test_deadlines_sorted_and_filtered():
    found = deadlines(FakeCanvas(), days=7, now=NOW)
    assert [d["name"] for d in found] == ["HW7", "Essay"]  # no date, old and too far are skipped
    assert [d["done"] for d in found] == [True, False]
    assert found[0]["due"] == "2026-12-08 23:59"  # Almaty time, not UTC


def test_agent_reads_canvas_through_mcp(monkeypatch):
    monkeypatch.setitem(mcp_client.SERVERS, "canvas", make_server(FakeCanvas()))
    model = FakeModel([
        PLAN,
        [("canvas_deadlines", {"days": 30})],
        [("canvas_assignment", {"course_id": 2, "assignment_id": 21})],
        "Essay is due on 10 December, 500 words.",
    ])
    state = run_agent("what do I have to do?", model=model, approve=lambda t, a: False)
    assert [t["status"] for t in state["trace"]] == ["ok", "ok"]
    assert state["stop"] == "done"


def test_bad_canvas_arguments_are_rejected():
    model = FakeModel([PLAN, [("canvas_deadlines", {"days": 365}),
                              ("canvas_assignment", {"course_id": "AI", "assignment_id": 1})], "ok"])
    state = run_agent("deadlines", model=model, approve=lambda t, a: False)
    assert [t["status"] for t in state["trace"]] == ["invalid", "invalid"]


def test_canvas_error_comes_back_as_data(monkeypatch):
    monkeypatch.setitem(mcp_client.SERVERS, "canvas", make_server(FakeCanvas(broken=True)))
    result = mcp_client.call("canvas", "list_courses", {})
    assert "token" in result["error"]
