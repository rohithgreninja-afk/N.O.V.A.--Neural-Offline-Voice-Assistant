import re
from datetime import datetime

from config import ROOT


def clean(text):
    text = re.sub(r"[*_#`>|]+", "", text or "")
    return re.sub(r"\s+", " ", text).strip()


def short(text, n=3):
    """First n sentences, stripped of markdown, so it sounds fine when spoken."""
    parts = re.split(r"(?<=[.!?])\s+", clean(text))
    return " ".join(parts[:n])


def save(folder, label, text):
    d = ROOT / "data" / folder
    d.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")[:40] or "item"
    path = d / f"{datetime.now():%Y%m%d-%H%M}-{slug}.md"
    path.write_text(text, encoding="utf-8")
    return path
