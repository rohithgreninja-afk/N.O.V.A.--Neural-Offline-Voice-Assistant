"""Google Calendar — read-only. Replaces the local JSON calendar for list/search."""
from datetime import datetime, timedelta, timezone

from googleapiclient.discovery import build

from . import google_auth


def _service():
    return build("calendar", "v3", credentials=google_auth.get_creds(), cache_discovery=False)


def _fmt(dt_str):
    """Turn an RFC 3339 or date string into a spoken phrase."""
    if "T" in dt_str:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00")).astimezone()
        day = "today" if dt.date() == datetime.now().date() else dt.strftime("%A %b %d")
        return day + " at " + dt.strftime("%I:%M %p").lstrip("0")
    dt = datetime.strptime(dt_str, "%Y-%m-%d")
    return dt.strftime("%A %B %d")


def calendar(action: str = "list", title: str = "", when: str = "") -> str:
    try:
        svc = _service()
    except FileNotFoundError as e:
        return str(e)
    except Exception as e:
        return f"Could not connect to Google Calendar: {e}"

    now = datetime.now(timezone.utc)
    w = (when or "today").lower()
    if "week" in w:
        lo, hi = now, now + timedelta(days=7)
        label = "this week"
    elif "tomorrow" in w:
        lo = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0)
        hi = lo + timedelta(days=1)
        label = "tomorrow"
    elif "yesterday" in w:
        lo = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0)
        hi = lo + timedelta(days=1)
        label = "yesterday"
    else:
        lo = now.replace(hour=0, minute=0, second=0)
        hi = lo + timedelta(days=1)
        label = "today"

    try:
        res = svc.events().list(
            calendarId="primary",
            timeMin=lo.isoformat(),
            timeMax=hi.isoformat(),
            maxResults=10,
            singleEvents=True,
            orderBy="startTime",
            q=title or None,
        ).execute()
    except Exception as e:
        return f"Could not fetch calendar: {e}"

    items = res.get("items", [])
    if not items:
        return f"Nothing on your Google Calendar {label}."
    out = []
    for e in items:
        start = e["start"].get("dateTime") or e["start"].get("date", "")
        out.append(f"{e.get('summary', 'Untitled')} {_fmt(start)}")
    return f"On your calendar {label}: " + "; ".join(out) + "."
