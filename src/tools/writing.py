import re

import pyperclip

from . import files, util


def draft_email(about: str = "", to: str = "") -> str:
    from brain import gemini_client

    text = gemini_client.generate(
        f"Draft an email. Recipient: {to or 'not specified'}. Request: {about}\n"
        "Output a line starting with 'Subject:', a blank line, then the body. Clear, concise, polite, "
        "no placeholders unless information is truly missing.",
        system="You write clear professional emails.", max_tokens=800)
    pyperclip.copy(text)
    path = util.save("drafts", about[:30], text)
    m = re.search(r"Subject:\s*(.+)", text)
    subject = f" Subject: {util.clean(m.group(1))}." if m else ""
    return f"Your draft is ready and copied to your clipboard.{subject} I also saved it as {path.name}."


def summarize_document(source: str = "") -> str:
    from brain import gemini_client

    src = (source or "").strip()
    if not src or "clipboard" in src.lower() or src.lower() in {"this", "it", "that"}:
        text = pyperclip.paste()
    else:
        p, ok = files.resolve(src)
        if not (ok and p.is_file()):
            hits = files.find_paths(src)
            p = hits[0] if hits else None
        if not p:
            return f"I couldn't find a file called {src}."
        text = files.read_any(p)
    if not text.strip():
        return "There is nothing to summarize."
    out = gemini_client.generate(
        "Summarize this in at most four plain spoken sentences, no markdown:\n\n" + text[:30000],
        system="You are Nova. You summarize documents accurately and briefly.", max_tokens=500)
    return util.short(out, 5)
