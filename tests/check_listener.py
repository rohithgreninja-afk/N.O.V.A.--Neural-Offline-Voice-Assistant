import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import main  # noqa: E402
from listener import listener  # noqa: E402

for s in ["Hey Jarvis, what time is it?", "Hey Javis!", "what time is it", "Jarvis", "Thanks.", "That's all"]:
    t = main.WAKE_PREFIX.sub("", s).strip()
    print(repr(s), "->", repr(t), "| DONE" if main.DONE.match(t) else "")

listener.flush()
print("mic ok, rms:", round(float(np.sqrt(np.mean(listener._read().astype(np.float32) ** 2))), 1))
print("silence returns None after 5s:", listener.record_utterance() is None)
