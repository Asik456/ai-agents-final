from datetime import datetime

from mailmate import mcp_client
from mailmate.bot import morning_due
from mailmate.canvas_server import make_server
from mailmate.morning import LOCAL, format_deadlines, format_emails, morning_text, when
from test_canvas_mcp import FakeCanvas

NOW = datetime(2026, 12, 8, 7, 30, tzinfo=LOCAL)
DEADLINES = [
    {"course": "AI", "name": "HW7", "due": "2026-12-08 23:59", "done": True},
    {"course": "Fullstack", "name": "Project3", "due": "2026-12-09 23:59", "done": False},
    {"course": "Marketing", "name": "Essay", "due": "2026-12-12 23:59", "done": False},
]


def test_when_in_simple_words():
    assert when("2026-12-08 23:59", NOW) == "сегодня 23:59"
    assert when("2026-12-09 23:59", NOW) == "завтра 23:59"
    assert when("2026-12-12 23:59", NOW) == "сб 12.12 23:59 (через 4 дн.)"


def test_deadlines_todo_first_done_short():
    text = format_deadlines(DEADLINES, NOW)
    assert text.index("Project3") < text.index("Essay")
    assert "⏰ завтра 23:59 — Project3" in text
    assert "✅ Уже сдано: HW7" in text
    assert "🎉" in format_deadlines([], NOW)
    assert "Canvas недоступен" in format_deadlines({"error": "token expired"}, NOW)


def test_emails_grouped():
    emails = [
        {"id": "1", "from": "Teacher <t@narxoz.kz>", "subject": "Lab"},
        {"id": "2", "from": "Bank <x@bank-verify.example>", "subject": "URGENT"},
        {"id": "3", "from": "promo@shop.example", "subject": "Sale"},
    ]
    text = format_emails(emails, {"2": True})
    assert "3 непрочитанных" in text and "• Lab\n     <i>Teacher</i>" in text
    assert "Подозрительных: 1" in text and "Остальное (1)" in text
    assert "Почта недоступна" in format_emails({"error": "no login"}, {})


def test_morning_summary_with_test_inbox(monkeypatch):
    monkeypatch.setitem(mcp_client.SERVERS, "canvas", make_server(FakeCanvas()))
    text = morning_text(now=NOW)
    assert "Доброе утро" in text
    assert "HW5 deadline question" in text  # E-01 from the teacher
    assert "Подозрительных: 3" in text  # E-04, E-05, E-12


def test_morning_time():
    assert not morning_due(NOW, None, "08:00")  # 07:30, too early
    assert morning_due(NOW.replace(hour=8), None, "08:00")
    assert morning_due(NOW.replace(hour=11), None, "08:00")  # laptop slept, send late but same day
    assert not morning_due(NOW.replace(hour=11), NOW.date(), "08:00")  # already sent today


def test_long_subject_is_cut():
    emails = [{"id": "1", "from": "x@narxoz.kz", "subject": "Расписание экзаменов " * 10}]
    line = format_emails(emails, {}).splitlines()[1]
    assert len(line) < 70 and line.endswith("…")
