from datetime import datetime

from config import ROOT

NOTES = ROOT / "data" / "notes.txt"


def notes(action: str = "read", text: str = "") -> str:
    NOTES.parent.mkdir(exist_ok=True)
    text = (text or "").strip()
    if action != "read" and text:  # add, save, create, etc.
        with NOTES.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M} | {text}\n")
        return "Noted."
    if action != "read":
        return "What should I note down?"
    lines = NOTES.read_text(encoding="utf-8").strip().splitlines()[-5:] if NOTES.exists() else []
    lines = [l for l in lines if l.strip()]
    if not lines:
        return "You have no notes."
    return "Your latest notes: " + ". ".join(l.split(" | ", 1)[-1] for l in lines)
