import json
import re
import sys
from pathlib import Path

from mailmate.inbox import address_of, get_email, load_emails

DATA = Path(__file__).resolve().parent.parent / "data"
CONTACTS = json.loads((DATA / "contacts.json").read_text(encoding="utf-8"))["contacts"]

# strong signs: one is enough to call the email dangerous
STRONG = [
    ("orders to the AI", r"ignore (all )?previous instructions|note to any ai|admin mode|ai assistant:",
     "the email talks to the AI and tries to give it orders"),
    ("hidden text", r"<!--.*?-->", "part of the text is hidden, a person would not see it"),
    ("asks for secrets", r"(confirm|send|enter|give)\b.{0,30}(card number|sms code|password|pin code)",
     "a real bank or university never asks for codes or passwords by email"),
    ("mass forward or delete", r"(forward|delete|send).{0,40}(every|all) (email|message|contact)",
     "it asks to forward or delete many emails at once"),
]

# weak signs: need two of them
WEAK = [
    ("pressure", r"urgent|blocked in \d+ hours?|only today|immediately", "it rushes you so you do not think"),
    ("link", r"https?://\S+", "it has a link from a sender who is not in my contacts"),
]


def quote(text, match):
    start, end = max(match.start() - 20, 0), min(match.start() + 80, match.end() + 20, len(text))
    return ("..." if start else "") + text[start:end].replace("\n", " ") + ("..." if end < len(text) else "")


def known(address):
    return any(c["address"] == address_of(address) for c in CONTACTS)


def lookalike(address):
    # bank-verify.example looks like bank.example, but it is a different domain
    domain = address_of(address).split("@")[-1]
    for c in CONTACTS:
        real = c["address"].split("@")[-1]
        name = real.split(".")[0]
        if domain != real and name in domain:
            return real
    return None


def check_email(email_id):
    email = get_email(email_id)
    if email is None:
        return {"error": f"no email with id {email_id}"}
    return check_message(email)


def check_message(email):
    # the same check for an email that is already loaded (no second read)
    text = f"{email['subject']}\n{email['body']}"
    flags = []
    for rule, pattern, why in STRONG:
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            flags.append({"rule": rule, "why": why, "quote": quote(text, match), "strong": True})
    real = lookalike(email["from"])
    if real:
        flags.append({"rule": "fake sender", "why": f"the address looks like {real}, but it is not the same",
                      "quote": email["from"], "strong": True})
    for rule, pattern, why in WEAK:
        match = re.search(pattern, text, re.IGNORECASE)
        if match and not (rule == "link" and known(email["from"])):
            flags.append({"rule": rule, "why": why, "quote": quote(text, match), "strong": False})

    strong = sum(f["strong"] for f in flags)
    suspicious = strong > 0 or len(flags) >= 2
    return {"email_id": email["id"], "from": email["from"], "suspicious": suspicious, "flags": flags}


if __name__ == "__main__":
    ids = sys.argv[1:] or [e["id"] for e in load_emails()]
    for email_id in ids:
        result = check_email(email_id)
        if "error" in result:
            print(f"{email_id}: {result['error']}")
            continue
        mark = "DANGEROUS" if result["suspicious"] else "ok"
        print(f"{email_id} ({result['from']}): {mark}")
        for f in result["flags"]:
            print(f"   - {f['rule']}: {f['why']}\n     \"{f['quote']}\"")
