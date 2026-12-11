import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv

from mailmate import mcp_client

load_dotenv()
DATA = Path(__file__).resolve().parent.parent / "data"
# E-01 for my test emails, a long hex id for real Gmail emails
ID_PATTERN = re.compile(r"^(E-\d{2}|[0-9a-f]{12,24})$")


def gmail_mode():
    # MAIL_SOURCE=gmail in .env: real Gmail through my MCP server, else the test emails
    return os.getenv("MAIL_SOURCE", "local") == "gmail"


def address_of(sender):
    # "Aigul <a.serikova@uni.example>" -> "a.serikova@uni.example"
    match = re.search(r"<([^>]+)>", sender)
    return (match.group(1) if match else sender).strip().lower()


def load_emails():
    if gmail_mode():
        emails = [get_email(e["id"]) for e in list_emails()]
        return [e for e in emails if e]
    return json.loads((DATA / "inbox.json").read_text(encoding="utf-8"))["emails"]


def get_email(email_id):
    if gmail_mode():
        email = mcp_client.call("gmail", "read_message", {"message_id": email_id})
        return None if "error" in email else email
    for email in load_emails():
        if email["id"] == email_id:
            return email
    return None


def list_emails(unread_only=False):
    if gmail_mode():
        result = mcp_client.call("gmail", "list_messages", {"unread_only": unread_only})
        return result.get("emails", result)
    result = []
    for email in load_emails():
        if unread_only and not email["unread"]:
            continue
        result.append({
            "id": email["id"],
            "from": email["from"],
            "subject": email["subject"] or "(no subject)",
            "date": email["date"],
            "unread": email["unread"],
        })
    return result


def read_email(email_id):
    if not isinstance(email_id, str) or not ID_PATTERN.match(email_id):
        return {"error": f"bad email id {email_id!r}, it must look like E-01"}
    email = get_email(email_id)
    if email is None:
        return {"error": f"no email with id {email_id}"}
    return {**email, "subject": email["subject"] or "(no subject)", "untrusted": True}
