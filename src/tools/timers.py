import json
import re
import threading
import time
from datetime import datetime

import dateparser

from config import ROOT

FILE = ROOT / "data" / "timers.json"
_lock = threading.Lock()
_items = {}
_counter = [0]

NUM = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty five": 45,
    "forty": 40, "sixty": 60,
}
_DUR = re.compile(
    r"(\d+(?:\.\d+)?|a|an|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|thirty|"
    r"forty five|forty|sixty)\s*(hours?|hrs?|minutes?|mins?|seconds?|secs?)\b", re.I)


def duration_seconds(text):
    t = text.lower()
    total = 1800.0 if re.search(r"\bhalf an hour\b|\bhalf hour\b", t) else 0.0
    for n, unit in _DUR.findall(t):
        v = float(n) if n[0].isdigit() else NUM[n]
        total += v * (3600 if unit.startswith("h") else 60 if unit.startswith("m") else 1)
    return total


def _human(sec):
    h, r = divmod(round(sec), 3600)
    m, s = divmod(r, 60)
    parts = [f"{n} {u}{'s' if n > 1 else ''}" for n, u in ((h, "hour"), (m, "minute"), (s, "second")) if n]
    return " and ".join(parts) or "0 seconds"


def _clock(ts):
    d = datetime.fromtimestamp(ts)
    day = "today" if d.date() == datetime.now().date() else d.strftime("%A")
    return f"{day} at " + d.strftime("%I:%M %p").lstrip("0")


def _save():
    FILE.parent.mkdir(exist_ok=True)
    data = {k: {x: y for x, y in v.items() if x != "t"} for k, v in _items.items()}
    FILE.write_text(json.dumps(data), encoding="utf-8")


def _fire(tid):
    with _lock:
        e = _items.pop(tid, None)
        _save()
    if not e:
        return
    from voice import tts

    label = e["label"]
    if e["kind"] == "reminder":
        tts.speak(f"Reminder: {label}." if label else "This is your reminder.")
    else:
        tts.speak(f"Timer done{' for ' + label if label else ''}.")


def _schedule(tid, e):
    t = threading.Timer(max(0.0, e["due"] - time.time()), _fire, args=(tid,))
    t.daemon = True
    t.start()
    e["t"] = t


def restore():
    """Reschedule timers and reminders saved before the last shutdown."""
    if not FILE.exists():
        return
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return
    for tid, e in data.items():
        if e["due"] > time.time():
            _items[tid] = e
            _schedule(tid, e)
            _counter[0] = max(_counter[0], int(tid))


def set_timer(action: str = "set", seconds: float = 0, label: str = "", at: str = "", kind: str = "timer") -> str:
    a = (action or "set").lower()
    with _lock:
        if a == "cancel":
            n = len(_items)
            for e in _items.values():
                e["t"].cancel()
            _items.clear()
            _save()
            return f"Cancelled {n} timer{'s' if n != 1 else ''} and reminders." if n else "You have nothing set."
        if a == "list":
            if not _items:
                return "You have no timers or reminders."
            out = []
            for e in sorted(_items.values(), key=lambda x: x["due"]):
                what = f" for {e['label']}" if e["label"] and e["kind"] == "timer" else f" to {e['label']}" if e["label"] else ""
                if e["kind"] == "timer":
                    out.append(f"timer with {_human(e['due'] - time.time())} left{what}")
                else:
                    out.append(f"reminder {_clock(e['due'])}{what}")
            return "You have " + "; ".join(out) + "."
    if at:
        when = dateparser.parse(at, settings={"PREFER_DATES_FROM": "future"})
        if not when:
            return "I could not understand that time."
        if not re.search(r"\d|noon|midnight|morning|evening|night|afternoon", at, re.I):
            when = when.replace(hour=9, minute=0, second=0)
        due, kind = when.timestamp(), "reminder"
        if due <= time.time():
            return "That time has already passed."
    elif seconds > 0:
        due = time.time() + seconds
    elif kind == "reminder":
        return "When should I remind you?" if not label else f"When should I remind you to {label}?"
    else:
        return "For how long?"
    with _lock:
        _counter[0] += 1
        tid = str(_counter[0])
        _items[tid] = {"due": due, "label": label.strip(), "kind": kind}
        _schedule(tid, _items[tid])
        _save()
    if kind == "reminder":
        return f"Okay, I'll remind you {_clock(due)}" + (f" to {label}." if label else ".")
    return f"Timer set for {_human(seconds)}" + (f" for {label}." if label else ".")
