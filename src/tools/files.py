import os
import re
import time
from pathlib import Path

from config import CONFIG

HOME = Path.home()
ALIASES = {
    "downloads": HOME / "Downloads", "documents": HOME / "Documents", "desktop": HOME / "Desktop",
    "pictures": HOME / "Pictures", "music": HOME / "Music", "videos": HOME / "Videos",
    "projects": Path(r"C:\Projects"), "home": HOME, "nova": Path(r"C:\Projects\Jarvis"),
    "jarvis": Path(r"C:\Projects\Jarvis"),
}
SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "AppData", "$RECYCLE.BIN"}


def roots():
    base = [Path(r"C:\Projects"), HOME / "Documents", HOME / "Downloads", HOME / "Desktop",
            HOME / "Pictures", HOME / "Music", HOME / "Videos"]
    return base + [Path(r) for r in CONFIG.get("files", {}).get("roots", [])]


def _inside(path, root):
    try:
        return path.resolve().is_relative_to(root.resolve())
    except OSError:
        return False


def resolve(text):
    """Turn a spoken folder or file name into a path. Returns (path, allowed)."""
    key = re.sub(r"\b(?:the|my|folder|directory|in|on|c drive|drive c)\b", " ", text.lower())
    key = re.sub(r"\s+", " ", key).strip()
    if key in ALIASES:
        path = ALIASES[key]
    else:
        path = Path(os.path.expandvars(text.strip().strip('"')))
        if not path.is_absolute():
            for r in roots():
                if (r / text.strip()).exists():
                    path = r / text.strip()
                    break
    return path, any(_inside(path, r) for r in roots())


def read_any(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)
    if path.suffix.lower() == ".docx":
        from docx import Document

        return "\n".join(p.text for p in Document(str(path)).paragraphs)
    return path.read_text(encoding="utf-8", errors="ignore")


def find_paths(query, limit=5, seconds=6):
    words = [w for w in re.split(r"\W+", query.lower()) if w]
    hits, end = [], time.time() + seconds
    for r in roots():
        for dirpath, dirs, names in os.walk(r):
            dirs[:] = [d for d in dirs if d not in SKIP]
            for n in names:
                if words and all(w in n.lower() for w in words):
                    hits.append(Path(dirpath) / n)
            if len(hits) >= limit or time.time() > end:
                return hits[:limit]
    return hits


def files(action: str = "list", path: str = "", query: str = "") -> str:
    a = (action or "list").lower()
    if a == "find":
        hits = find_paths(query or path)
        if not hits:
            return f"I couldn't find a file matching {query or path}."
        if len(hits) == 1:
            return f"I found {hits[0].name} in {hits[0].parent.name}."
        return f"I found {len(hits)} matches. " + "; ".join(f"{h.name} in {h.parent.name}" for h in hits[:3]) + "."
    p, ok = resolve(path or "projects")
    if not ok:
        return "I can only look inside your Projects, Documents, Downloads, Desktop, Pictures, Music and Videos folders."
    if not p.exists():
        return f"I couldn't find {path}."
    if a == "open":
        os.startfile(p)
        return f"Opening {p.name}."
    if a == "read":
        if not p.is_file():
            return "That is a folder, not a file."
        return " ".join(read_any(p).split())[:500] or "That file is empty."
    if p.is_file():
        return f"{p.name} is a file, {p.stat().st_size // 1024} kilobytes."
    items = [i for i in sorted(p.iterdir(), key=lambda x: x.name.lower()) if not i.name.startswith((".", "$"))]
    d = [i.name for i in items if i.is_dir()]
    f = [i.name for i in items if i.is_file()]
    out = f"{p.name} has {len(d)} folders and {len(f)} files."
    if d:
        out += " Folders: " + ", ".join(d[:8]) + "."
    if f:
        out += " Files: " + ", ".join(f[:5]) + "."
    return out
