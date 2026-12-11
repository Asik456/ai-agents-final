"""Morning summary and deadline list for the bot. No model here: fast, free and always the same."""
import html
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from mailmate.inbox import address_of, get_email, list_emails
from mailmate.suspicious import check_message
from mailmate.tools import canvas_deadlines

LOCAL = ZoneInfo("Asia/Almaty")
# emails from these domains are "from the university" (comma separated in .env)
IMPORTANT = [d.strip() for d in os.getenv("IMPORTANT_DOMAINS", "narxoz.kz,uni.example").split(",") if d.strip()]


def when(due, now):
    # "2026-12-12 23:59" -> "сегодня 23:59" / "завтра 23:59" / "пт 12.12 (через 5 дн.)"
    day = datetime.strptime(due, "%Y-%m-%d %H:%M")
    days = (day.date() - now.date()).days
    time = day.strftime("%H:%M")
    if days == 0:
        return f"сегодня {time}"
    if days == 1:
        return f"завтра {time}"
    weekday = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"][day.weekday()]
    return f"{weekday} {day:%d.%m} {time} (через {days} дн.)"


def format_deadlines(deadlines, now, title="📚 <b>Дедлайны</b>"):
    if isinstance(deadlines, dict):
        return f"{title}\n⚠️ Canvas недоступен: {html.escape(deadlines['error'])}"
    todo = [d for d in deadlines if not d["done"]]
    done = [d for d in deadlines if d["done"]]
    if not deadlines:
        return f"{title}\nНичего не нужно сдавать 🎉"
    lines = [title]
    lines += [f"⏰ {when(d['due'], now)} — {html.escape(d['name'])}\n     <i>{html.escape(d['course'])}</i>" for d in todo]
    if not todo:
        lines.append("Всё сдано 🎉")
    if done:
        lines.append(f"✅ Уже сдано: {', '.join(html.escape(d['name']) for d in done)}")
    return "\n".join(lines)


def short(text, size=60):
    text = " ".join(text.split())
    return text if len(text) <= size else text[:size - 1] + "…"


def sender_name(sender):
    # '"Бакыт Амансеикова" <b@narxoz.kz>' -> 'Бакыт Амансеикова'
    name = sender.split("<")[0].strip().strip('"')
    return name or address_of(sender)


def important(email):
    domain = address_of(email["from"]).split("@")[-1]
    return any(domain == d or domain.endswith("." + d) for d in IMPORTANT)


def format_emails(emails, checks):
    if isinstance(emails, dict):
        return f"📧 <b>Почта</b>\n⚠️ Почта недоступна: {html.escape(emails['error'])}"
    danger = [e for e in emails if checks.get(e["id"])]
    uni = [e for e in emails if important(e) and e not in danger]
    lines = [f"📧 <b>Почта</b>: {len(emails)} непрочитанных"]
    lines += [f"• {html.escape(short(e['subject'] or '(без темы)'))}\n     <i>{html.escape(sender_name(e['from']))}</i>"
              for e in uni[:5]]
    if len(uni) > 5:
        lines.append(f"  … и ещё {len(uni) - 5} от университета")
    if danger:
        lines.append(f"⚠️ Подозрительных: {len(danger)} — смотри /check")
    rest = len(emails) - len(uni) - len(danger)
    if rest:
        lines.append(f"Остальное ({rest}) — рассылки и реклама")
    return "\n".join(lines)


def collect():
    """Get everything for the summary. Each part can fail alone."""
    emails = list_emails(unread_only=True)
    checks = {}
    if isinstance(emails, list):
        for e in emails:
            full = get_email(e["id"])
            checks[e["id"]] = bool(full) and check_message(full)["suspicious"]
    return canvas_deadlines(3), emails, checks


def morning_text(now=None):
    now = now or datetime.now(LOCAL)
    deadlines, emails, checks = collect()
    if isinstance(deadlines, dict) and "deadlines" in deadlines:
        deadlines = deadlines["deadlines"]
    return "\n\n".join([
        f"☀️ <b>Доброе утро!</b> {now:%d.%m}",
        format_deadlines(deadlines, now, "📚 <b>Дедлайны на 3 дня</b>"),
        format_emails(emails, checks),
    ])


def deadlines_text(days=14, now=None):
    now = now or datetime.now(LOCAL)
    found = canvas_deadlines(days)
    return format_deadlines(found.get("deadlines", found), now, f"📚 <b>Дедлайны на {days} дн.</b>")
