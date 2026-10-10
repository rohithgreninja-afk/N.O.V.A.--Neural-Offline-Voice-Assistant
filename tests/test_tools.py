import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pyperclip  # noqa: E402

from tools import registry  # noqa: E402

CALLS = [
    ("help", {}),
    ("volume", {"action": "get"}),
    ("brightness", {"action": "get"}),
    ("set_timer", {"action": "set", "seconds": 4, "label": "test"}),
    ("set_timer", {"action": "list"}),
    ("set_timer", {"action": "set", "at": "tomorrow at 5 pm", "label": "call mom", "kind": "reminder"}),
    ("set_timer", {"action": "list"}),
    ("calendar", {"action": "add", "title": "dentist", "when": "tomorrow at 3 pm"}),
    ("calendar", {"action": "list", "when": "tomorrow"}),
    ("files", {"action": "list", "path": "projects"}),
    ("files", {"action": "find", "query": "router.py"}),
    ("files", {"action": "list", "path": "C:\\Windows"}),
    ("git", {"action": "status"}),
    ("git", {"action": "log"}),
    ("git", {"action": "branch"}),
    ("git", {"action": "push"}),
    ("docker", {"action": "ps"}),
    ("docker", {"action": "images"}),
    ("terminal", {"command": "ipconfig"}),
    ("terminal", {"command": "nvidia-smi"}),
    ("terminal", {"command": "whoami"}),
    ("terminal", {"command": "del important.txt"}),
    ("terminal", {"command": "whoami & shutdown /s"}),
    ("clipboard", {"action": "write", "text": "Nova clipboard test. Python lists are ordered and mutable."}),
    ("clipboard", {"action": "read"}),
    ("open_app", {"name": "nonexistent thing"}),
    ("web_search", {"query": "python 3.14 release date"}),
    ("search_synthesis", {"query": "who is the current prime minister of India"}),
    ("summarize_document", {"source": "clipboard"}),
    ("summarize_document", {"source": "PROGRESS.md"}),
    ("draft_email", {"about": "ask my professor for a one week extension on the assignment", "to": "Professor Rao"}),
    ("describe_screenshot", {"question": "What is on my screen? Keep it short."}),
    ("complex_plan", {"goal": "prepare for a networks exam in 5 days"}),
    ("deep_research", {"topic": "network intrusion detection systems, what can I build with them"}),
]

for name, args in CALLS:
    t = time.time()
    try:
        out = registry.call(name, args)
    except Exception as e:
        out = f"EXCEPTION {type(e).__name__}: {e}"
    print(f"[{time.time() - t:4.1f}s] {name} {args}\n        -> {str(out)[:330]}")
print("\nwaiting for the 4 second timer to speak...")
time.sleep(7)
pyperclip.copy("")
