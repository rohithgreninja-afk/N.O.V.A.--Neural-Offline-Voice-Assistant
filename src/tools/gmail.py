"""Gmail — read-only. Unread count, latest inbox, search."""
import base64
import re

from googleapiclient.discovery import build

from . import google_auth, util


def _service():
    return build("gmail", "v1", credentials=google_auth.get_creds(), cache_discovery=False)


def _headers(msg, *names):
    hdrs = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    return [hdrs.get(n.lower(), "") for n in names]


def _snippet(msg):
    return util.clean(msg.get("snippet", ""))


def _body(msg):
    """Extract plain text body, up to 800 chars."""
    def _walk(part):
        mime = part.get("mimeType", "")
        if mime == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore")
        for sub in part.get("parts", []):
            r = _walk(sub)
            if r:
                return r
        return ""
    return util.clean(_walk(msg.get("payload", {})))[:800]


def mail(action: str = "unread", query: str = "", count: int = 5) -> str:
    try:
        svc = _service()
    except FileNotFoundError as e:
        return str(e)
    except Exception as e:
        return f"Could not connect to Gmail: {e}"

    a = (action or "unread").lower()

    try:
        if a == "unread":
            res = svc.users().messages().list(
                userId="me", q="is:unread in:inbox", maxResults=count).execute()
            msgs = res.get("messages", [])
            if not msgs:
                return "Your inbox is empty."
            n = res.get("resultSizeEstimate", len(msgs))
            details = []
            for m in msgs[:3]:
                full = svc.users().messages().get(userId="me", id=m["id"], format="metadata",
                                                   metadataHeaders=["From", "Subject"]).execute()
                sender, subject = _headers(full, "From", "Subject")
                sender = re.sub(r"<.*?>", "", sender).strip() or sender
                details.append(f"{sender}: {subject or '(no subject)'}")
            intro = f"You have {n} unread email{'s' if n != 1 else ''}. "
            return intro + "; ".join(details) + ("." if details else "")

        if a in ("search", "find"):
            if not query:
                return "What should I search for in your mail?"
            res = svc.users().messages().list(userId="me", q=query, maxResults=5).execute()
            msgs = res.get("messages", [])
            if not msgs:
                return f"No emails found for {query}."
            details = []
            for m in msgs[:3]:
                full = svc.users().messages().get(userId="me", id=m["id"], format="metadata",
                                                   metadataHeaders=["From", "Subject", "Date"]).execute()
                sender, subject, date = _headers(full, "From", "Subject", "Date")
                sender = re.sub(r"<.*?>", "", sender).strip() or sender
                details.append(f"{sender}: {subject or '(no subject)'}")
            return f"Found {len(msgs)} email{'s' if len(msgs) != 1 else ''}. " + "; ".join(details) + "."

        if a == "read":
            res = svc.users().messages().list(
                userId="me", q=query or "in:inbox", maxResults=1).execute()
            msgs = res.get("messages", [])
            if not msgs:
                return "No email found."
            full = svc.users().messages().get(userId="me", id=msgs[0]["id"], format="full").execute()
            sender, subject = _headers(full, "From", "Subject")
            sender = re.sub(r"<.*?>", "", sender).strip() or sender
            body = _body(full) or _snippet(full)
            return f"Email from {sender}. Subject: {subject}. {body[:400]}"

        if a in ("latest", "inbox"):
            res = svc.users().messages().list(userId="me", q="in:inbox", maxResults=count).execute()
            msgs = res.get("messages", [])
            if not msgs:
                return "Your inbox is empty."
            details = []
            for m in msgs[:5]:
                full = svc.users().messages().get(userId="me", id=m["id"], format="metadata",
                                                   metadataHeaders=["From", "Subject"]).execute()
                sender, subject = _headers(full, "From", "Subject")
                sender = re.sub(r"<.*?>", "", sender).strip() or sender
                details.append(f"{sender}: {subject or '(no subject)'}")
            return "Latest emails: " + "; ".join(details) + "."

    except Exception as e:
        return f"Gmail error: {e}"

    return "I can check unread mail, search, read, or list your inbox."
