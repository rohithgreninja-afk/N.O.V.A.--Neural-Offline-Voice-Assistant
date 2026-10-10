import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brain import brain  # noqa: E402
from tools import registry  # noqa: E402

print("--- cloud tools (spaced out)")
for name, args in [
    ("draft_email", {"about": "ask my professor for a one week extension on the assignment", "to": "Professor Rao"}),
    ("describe_screenshot", {"question": "What is on my screen? Keep it short."}),
    ("complex_plan", {"goal": "prepare for a networks exam in 5 days"}),
    ("deep_research", {"topic": "network intrusion detection systems, what can I build with them"}),
]:
    t = time.time()
    try:
        out = registry.call(name, args)
    except Exception as e:
        out = f"EXCEPTION {str(e)[:150]}"
    print(f"[{time.time() - t:4.1f}s] {name}\n        -> {out[:420]}")
    time.sleep(6)

print("\n--- end to end through the brain")
for q in ["git status in kronos", "which branch am I on in Lightweight-Explainable-NIDS", "what can you do",
          "tell me a joke", "copy that", "what's on my clipboard", "what's the weather", "and in Delhi",
          "explain this error: ZeroDivisionError division by zero", "Power down", "set a timer for 3 seconds"]:
    t = time.time()
    a = brain.handle(q)
    print(f"[{time.time() - t:4.1f}s] {q}\n        -> {a[:260]}")
time.sleep(6)
