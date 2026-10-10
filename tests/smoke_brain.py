import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brain import brain  # noqa: E402
from tools import registry  # noqa: E402

# (utterance, expected tool name or None)
CASES = [
    ("what time is it", "get_time"),
    ("what's today's date", "get_time"),
    ("note down buy milk tomorrow", "notes"),
    ("add a note call the dentist", "notes"),
    ("read my notes", "notes"),
    ("explain this error: IndexError list index out of range", "explain_error"),
    ("what does TypeError NoneType is not subscriptable mean", "explain_error"),
    ("hello how are you", None),
    ("what is the capital of France", None),
    ("tell me a joke", None),
]

ok = 0
for text, expected in CASES:
    t = time.time()
    r = brain.router.route(text, [])
    hit = r["tool"] == expected
    ok += hit
    print(f"{'PASS' if hit else 'FAIL'} route={r['tool']!s:14} want={expected!s:14} {time.time() - t:.1f}s | {text}")
print(f"\nrouting: {ok}/{len(CASES)}")

print("\nEnd to end:")
for text in ["what time is it", "note down test note from smoke test", "read my notes", "explain this error: KeyError name",
             "what is the capital of France"]:
    t = time.time()
    print(f"- {text}\n  -> {brain.handle(text)}  ({time.time() - t:.1f}s)")
