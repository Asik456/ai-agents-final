"""Log in to Gmail once. Saves the token in .private/ (not in git)."""
from google_auth_oauthlib.flow import InstalledAppFlow

from mailmate.gmail_server import ROOT, TOKEN

# read emails + create drafts. My MCP server has no send tool.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.compose"]
CLIENT = ROOT / ".private" / "google-client.json"

if __name__ == "__main__":
    if not CLIENT.exists():
        raise SystemExit(f"Put the OAuth client file from Google Cloud here: {CLIENT}")
    creds = InstalledAppFlow.from_client_secrets_file(CLIENT, SCOPES).run_local_server(port=0)
    TOKEN.write_text(creds.to_json())
    print(f"Done, token saved in {TOKEN}")
