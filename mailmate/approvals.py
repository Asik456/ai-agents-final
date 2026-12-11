import html
import re
import threading
import uuid

APPROVE_TIMEOUT = 300  # 5 minutes, no answer means "no"

STOPS = {
    "step limit": "слишком много шагов, я остановился",
    "tool call limit": "слишком много вызовов, я остановился",
}


class Approvals:
    """Questions to the user that wait for a yes/no button."""

    def __init__(self):
        self.pending = {}

    def new(self):
        key = uuid.uuid4().hex[:8]
        self.pending[key] = {"event": threading.Event(), "answer": False}
        return key

    def wait(self, key, timeout=APPROVE_TIMEOUT):
        box = self.pending[key]
        box["event"].wait(timeout)
        self.pending.pop(key, None)
        return box["answer"]

    def answer(self, key, yes):
        box = self.pending.get(key)
        if box is None:
            return False  # unknown or too late
        box["answer"] = yes
        box["event"].set()
        return True


def is_allowed(user_id, allowed_id):
    return allowed_id is not None and str(user_id) == str(allowed_id).strip()


def to_html(text):
    # the model writes Markdown, Telegram shows it as raw stars, so I turn it into simple HTML
    text = html.escape(text)
    text = re.sub(r"^#+\s*(.+)$", r"<b>\1</b>", text, flags=re.M)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"^\s*[-*]\s+", "• ", text, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def format_answer(state):
    """Only what the user needs: the answer, or why the agent stopped."""
    answer = to_html(state.get("answer") or "")
    if state["stop"] == "done":
        if state.get("result") == "partial":
            # the model said "done", but my check did not find everything (see /details)
            return f"⚠️ Проверка: сделано не всё, смотри /details\n\n{answer}"
        return answer or "Готово."
    reason = STOPS.get(state["stop"], state["stop"])
    return f"⚠️ {html.escape(reason)}\n\n{answer}".strip()


def format_details(state):
    """Plan, steps and stop reason, for /details."""
    lines = ["Plan:"] + [f"  {step}" for step in state.get("plan", [])]
    lines.append("\nSteps:")
    lines += [f"  {t['step']}. {t['tool']} -> {t['status']}" for t in state.get("trace", [])]
    lines += [f"  replan after {reason}" for reason in state.get("replans", [])]
    lines.append(f"\nStop: {state['stop']}, result: {state.get('result')}")
    lines += [f"  check {c['tool']} -> {'ok' if c['verified'] else 'NOT FOUND'}" for c in state.get("checks", [])]
    return "\n".join(lines)


def format_approval(tool, args):
    if tool == "send_email":
        return (f"📤 <b>Отправить письмо?</b>\n\nКому: {html.escape(args.get('to', ''))}\n"
                f"Тема: {html.escape(args.get('subject', ''))}\n\n{html.escape(args.get('text', ''))}")
    shown = "\n".join(f"{k}: {html.escape(str(v))}" for k, v in args.items())
    return f"<b>Разрешить {html.escape(tool)}?</b>\n\n{shown}"
