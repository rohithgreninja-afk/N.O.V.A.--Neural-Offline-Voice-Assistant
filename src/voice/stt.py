import os

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from faster_whisper import WhisperModel  # noqa: E402

from config import CONFIG  # noqa: E402

_model = None


def load():
    global _model
    if _model is None:
        v = CONFIG["voice"]
        _model = WhisperModel(
            v["whisper_model"], device=v["whisper_device"], compute_type="int8", cpu_threads=8
        )
    return _model


PROMPT = (
    "Nova voice commands. Nova, what time is it. What's the weather in Bengaluru, Mumbai, Delhi, Chennai, "
    "Hyderabad, Kolkata. Note down buy milk. Read my notes. Explain this error. "
    "Set a timer for 5 minutes. Remind me to call mom at 5 PM. Quit."
)


def transcribe(audio):
    """audio: float32 mono 16 kHz numpy array. Returns empty string if speech confidence is low."""
    segments, info = load().transcribe(
        audio, language="en", beam_size=1, vad_filter=True,
        initial_prompt=PROMPT, condition_on_previous_text=False,
    )
    parts = []
    for s in segments:
        if s.no_speech_prob > 0.6:   # Whisper is more than 60% sure this is not speech — skip
            continue
        text = s.text.strip()
        if text:
            parts.append(text)
    result = " ".join(parts).strip()
    # Reject very short results that look like hallucinations (single chars, just numbers, etc.)
    words = result.split()
    if len(words) <= 1 and not any(c.isalpha() for c in result):
        return ""
    return result
