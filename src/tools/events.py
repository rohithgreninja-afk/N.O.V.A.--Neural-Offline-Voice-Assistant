import json
from datetime import datetime, timedelta

import dateparser

from config import ROOT

FILE = ROOT / "data" / "calendar.json"


def _load():
    if FILE.exists():
        try:
            return json.loads(FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def _fmt(dt):
    return dt.strftime("%A %B %d at ") + dt.strftime("%I:%M %p").lstrip("0")


def calendar(action: str = "list", title: str = "", when: str = "") -> str:
    events = _load()
    if (action or "list").lower() == "add":
        dt = dateparser.parse(when, settings={"PREFER_DATES_FROM": "future"}) if when else None
        if not title.strip() or not dt:
            return "I need an event name and a time, like add dentist tomorrow at 3 pm."
        events.append({"title": title.strip(), "start": dt.isoformat()})
        FILE.parent.mkdir(exist_ok=True)
        FILE.write_text(json.dumps(events), encoding="utf-8")
        return f"Added {title.strip()} on {_fmt(dt)}."
    w = (when or "today").lower()
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if "week" in w:
        lo, hi = today, today + timedelta(days=7)
    elif "tomorrow" in w:
        lo, hi = today + timedelta(days=1), today + timedelta(days=2)
    else:
        lo, hi = today, today + timedelta(days=1)
    mine = sorted(
        (e for e in events if lo <= datetime.fromisoformat(e["start"]) < hi), key=lambda e: e["start"]
    )
    label = "this week" if "week" in w else "tomorrow" if "tomorrow" in w else "today"
    if not mine:
        return f"Nothing on your calendar {label}."
    return f"On your calendar {label}: " + "; ".join(
        f"{e['title']} {_fmt(datetime.fromisoformat(e['start']))}" for e in mine[:6]
    ) + "."
