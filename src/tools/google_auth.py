"""
Google OAuth2 helper — shared by calendar and gmail tools.
First run opens a browser for consent. token.json is saved and reused afterwards.

Required scopes:
  https://www.googleapis.com/auth/calendar.readonly
  https://www.googleapis.com/auth/gmail.readonly
"""
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from config import CONFIG, ROOT

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.readonly",
]
G = CONFIG.get("google", {})
CREDS_FILE = Path(G.get("credentials_file", "credentials.json"))
if not CREDS_FILE.is_absolute():
    CREDS_FILE = ROOT / CREDS_FILE
TOKEN_FILE = Path(G.get("token_file", "token.json"))
if not TOKEN_FILE.is_absolute():
    TOKEN_FILE = ROOT / TOKEN_FILE

_creds = None


def get_creds():
    global _creds
    if _creds and _creds.valid:
        return _creds
    if TOKEN_FILE.exists():
        _creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not _creds or not _creds.valid:
        if _creds and _creds.expired and _creds.refresh_token:
            _creds.refresh(Request())
            TOKEN_FILE.write_text(_creds.to_json(), encoding="utf-8")
            return _creds
        if not CREDS_FILE.exists():
            raise FileNotFoundError(
                f"Google credentials not found at {CREDS_FILE}. "
                "Download credentials.json from Google Cloud Console and place it in the project root."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_FILE), SCOPES)
        _creds = flow.run_local_server(port=0, open_browser=True)
        TOKEN_FILE.write_text(_creds.to_json(), encoding="utf-8")
    return _creds
