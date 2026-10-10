import os
import re
import subprocess
import webbrowser
from urllib.parse import quote

from config import CONFIG

APPS = {
    "chrome": "chrome", "notepad": "notepad", "calculator": "calc",
    "terminal": "wt", "command prompt": "cmd", "powershell": "powershell",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "settings": "ms-settings:", "task manager": "taskmgr", "paint": "mspaint",
    "code": "code", "vs code": "code", "vscode": "code", "cursor": "cursor",
    "spotify": "spotify:", "whatsapp": "whatsapp:",
}
SITES = {
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "google": "https://www.google.com",
    "maps": "https://maps.google.com",
    "claude": "https://claude.ai",
    "calendar": "https://calendar.google.com",
    "mail": "https://mail.google.com",
}
OPERA_SITES = {"youtube", "gmail", "mail", "calendar", "google", "maps"}
_OPERA = None


def _opera_path():
    global _OPERA
    if _OPERA is None:
        _OPERA = CONFIG.get("apps", {}).get("opera gx") or CONFIG.get("apps", {}).get("opera") or ""
    return _OPERA


def _open_in_opera(url):
    """Open a URL in Opera GX. Uses cmd /c start for reliability when Opera is already running."""
    opera = _opera_path()
    if not opera or not os.path.exists(opera):
        webbrowser.open(url)
        return
    # cmd /c start is the most reliable way to open a URL in a running Chromium browser on Windows
    subprocess.Popen(
        ["cmd", "/c", "start", "", opera, url],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def _open_url(url, site_key=""):
    if site_key in OPERA_SITES:
        _open_in_opera(url)
    else:
        webbrowser.open(url)


def open_app(name: str = "") -> str:
    key = re.sub(r"^(?:the|my)\s+", "", name.lower().strip())
    key = re.sub(r"\s+(?:app|application|website|site|page|please)$", "", key).strip()
    if key in SITES:
        _open_url(SITES[key], key)
        return f"Opening {key}."
    target = {**APPS, **CONFIG.get("apps", {})}.get(key)
    if not target:
        return f"I don't know an app called {key}. You can add it under apps in config dot json."
    try:
        if target.startswith("http"):
            _open_url(target, key)
        elif target.endswith(":") or os.path.isabs(target):
            os.startfile(target)
        else:
            subprocess.Popen(["cmd", "/c", "start", "", target], creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError:
        return f"I couldn't open {key}."
    return f"Opening {key}."


def youtube_search(query: str = "") -> str:
    if not query.strip():
        _open_in_opera("https://www.youtube.com")
        return "Opening YouTube."
    url = f"https://www.youtube.com/results?search_query={quote(query)}"
    _open_in_opera(url)
    return f"Searching YouTube for {query}."


def _contact_number(name: str) -> str:
    """Look up a phone number by contact name from config.json contacts."""
    contacts = CONFIG.get("contacts", {})
    key = name.lower().strip()
    # exact match first, then partial
    if key in contacts:
        return str(contacts[key])
    for k, v in contacts.items():
        if key in k or k in key:
            return str(v)
    return ""


def whatsapp(action: str = "open", contact: str = "", message: str = "") -> str:
    """Open WhatsApp, or compose a message to a contact (opens WhatsApp with message pre-filled)."""
    a = (action or "open").lower()
    if a == "open" and not contact:
        try:
            os.startfile("whatsapp:")
        except OSError:
            return "WhatsApp doesn't seem to be installed."
        return "Opening WhatsApp."
    if not contact:
        return "Who should I send the message to?"
    number = _contact_number(contact)
    if not number and not contact.lstrip("+").isdigit():
        return (
            f"I don't have {contact} in your contacts. "
            "Add them to contacts in config dot json, or say the phone number directly."
        )
    phone = (number or contact).lstrip("+").replace(" ", "").replace("-", "")
    text_param = f"&text={quote(message)}" if message else ""
    try:
        os.startfile(f"whatsapp://send/?phone={phone}{text_param}")
    except OSError:
        return "WhatsApp doesn't seem to be installed."
    if message:
        return f"WhatsApp is open with your message to {contact}. Press send when ready."
    return f"Opening WhatsApp chat with {contact}."
