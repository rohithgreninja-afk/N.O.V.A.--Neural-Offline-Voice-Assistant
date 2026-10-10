import pyperclip

from . import util


def web_search(query: str = "") -> str:
    from ddgs import DDGS

    if not query.strip():
        return "What should I search for?"
    try:
        results = DDGS().text(query, max_results=4)
    except Exception:
        return "I could not reach the search engine."
    if not results:
        return "I found nothing for that."
    return "Search results. " + " ".join(
        f"{i}. {util.clean(r.get('title', ''))}: {util.clean(r.get('body', ''))[:220]}"
        for i, r in enumerate(results, 1)
    )


def clipboard(action: str = "read", text: str = "") -> str:
    a = (action or "read").lower()
    if a == "write":
        if not text.strip():
            return "There is nothing to copy."
        pyperclip.copy(text)
        return "Copied to your clipboard."
    if a == "clear":
        pyperclip.copy("")
        return "Clipboard cleared."
    content = pyperclip.paste().strip()
    if not content:
        return "Your clipboard is empty."
    return "Your clipboard says: " + util.clean(content)[:300] + ("..." if len(content) > 300 else "")
