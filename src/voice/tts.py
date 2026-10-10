import re
import threading

import sounddevice as sd
from piper import PiperVoice

from config import CONFIG, ROOT

MODEL = ROOT / "models" / f"{CONFIG['voice']['piper_model']}.onnx"
_voice = None
_lock = threading.Lock()  # one voice at a time, so timer alerts and replies never overlap


def load():
    global _voice
    if _voice is None:
        _voice = PiperVoice.load(MODEL)
    return _voice


def _clean(text):
    return re.sub(r"[*_#`>]", "", text).strip()


def speak(text):
    """Synthesize sentence by sentence and play as each one is ready."""
    text = _clean(text)
    if not text:
        return
    voice = load()
    with _lock, sd.OutputStream(samplerate=voice.config.sample_rate, channels=1, dtype="int16") as out:
        for chunk in voice.synthesize(text):
            out.write(chunk.audio_int16_array.reshape(-1, 1))
