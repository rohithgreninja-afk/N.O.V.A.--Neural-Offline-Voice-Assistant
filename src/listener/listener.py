import time
from collections import deque

import numpy as np
import sounddevice as sd
from openwakeword.model import Model

from config import CONFIG

SR = 16000
FRAME = 1280  # 80 ms, the frame size openwakeword expects
WAKE = CONFIG["wake_word"]
DEV = CONFIG["voice"]["mic_device"]
END_SILENCE = 0.7  # seconds of quiet that ends an utterance
MAX_SEC = 20
NO_SPEECH_SEC = 5
VAD_SKIP = 5  # ignore the first frames (beep bleed, tail of the wake phrase)
MIN_RUN = 3  # consecutive loud frames that count as speech starting (about 0.25 s)
PRE_FRAMES = 20  # 1.6 s of audio kept from before the wake word fired

_oww = None
_stream = None
_peak = 0.0
_ring = deque(maxlen=PRE_FRAMES)
_pre = []


def _mic():
    """One mic stream stays open for the whole session, so there is no start-up gap after wake."""
    global _stream
    if _stream is None:
        _stream = sd.InputStream(
            samplerate=SR, channels=1, dtype="int16", blocksize=FRAME, device=DEV, latency="low"
        )
        _stream.start()
    return _stream


def _read():
    frame, _ = _mic().read(FRAME)
    return frame[:, 0]


def flush():
    s = _mic()
    if s.read_available:
        s.read(s.read_available)


def _wake_model():
    global _oww
    if _oww is None:
        _oww = Model(wakeword_models=WAKE["models"], inference_framework="onnx")
    return _oww


def _wake_score():
    """Returns (score, rms, gain). Quiet mics get up to 6x digital gain for the wake model."""
    global _peak
    x = _read()
    _ring.append(x.copy())
    rms = float(np.sqrt(np.mean(x.astype(np.float32) ** 2)))
    _peak = max(_peak * 0.98, rms)
    gain = min(6.0, max(1.0, 1500.0 / _peak)) if _peak > 80 else 1.0
    y = np.clip(x.astype(np.float32) * gain, -32768, 32767).astype(np.int16)
    scores = _wake_model().predict(y)
    return (max(scores.values()) if scores else 0.0), rms, gain


def wait_for_wake():
    global _pre
    _wake_model().reset()
    flush()
    _ring.clear()
    while _wake_score()[0] < WAKE["threshold"]:
        pass
    _pre = list(_ring)  # the wake phrase plus anything said right after it


def wake_test(seconds=25):
    print("Say 'hey jarvis' a few times. Watch the score reach your threshold.")
    best, end = 0.0, time.time() + seconds
    _wake_model().reset()
    flush()
    while time.time() < end:
        score, rms, gain = _wake_score()
        best = max(best, score)
        bar = "#" * int(score * 30)
        print(f"\rmic {rms:5.0f}  gain {gain:3.1f}  score {score:4.2f} |{bar:<30}| best {best:4.2f}", end="", flush=True)
    print(f"\nBest score {best:.2f}. Threshold in config.json is {WAKE['threshold']}.")


def beep():
    t = np.linspace(0, 0.06, int(SR * 0.06), endpoint=False)
    sd.play((0.15 * np.sin(2 * np.pi * 880 * t) * 32767).astype("int16"), SR)  # non-blocking


def record_utterance():
    """Record until the speaker stops. Returns float32 mono 16 kHz, or None if nobody spoke."""
    global _pre
    frames, _pre = list(_pre), []
    levels, started, quiet, run = [], False, 0, 0
    per_sec = SR / FRAME
    for i in range(int(MAX_SEC * per_sec)):
        mono = _read()
        frames.append(mono.copy())
        levels.append(float(np.sqrt(np.mean(mono.astype(np.float32) ** 2))))
        if i < VAD_SKIP:
            continue
        floor = float(np.percentile(levels, 10))
        thr = min(max(350.0, 2.5 * floor), 1200.0)
        if levels[-1] > thr:
            run, quiet = run + 1, 0
            started = started or run >= MIN_RUN
        else:
            run = 0
            if started:
                quiet += 1
                if quiet >= END_SILENCE * per_sec:
                    break
        if not started and i >= NO_SPEECH_SEC * per_sec:
            return None
    if not started:
        return None
    audio = np.concatenate(frames).astype(np.float32) / 32768.0
    peak = float(np.abs(audio).max())
    if 0 < peak < 0.25:  # quiet mic: normalize so Whisper hears it properly
        audio *= min(0.5 / peak, 8.0)
    return audio
