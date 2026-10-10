import time

from google import genai
from google.genai import types

from config import CONFIG

MODEL = CONFIG["apis"]["gemini_model"]
_KEY = CONFIG["apis"]["gemini_api_key"]
# Tried in order when a model is overloaded (503) or out of quota (429). Lite models have separate quotas.
MODELS = [MODEL, "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]
client = genai.Client(api_key=_KEY, http_options=types.HttpOptions(timeout=10000))
_long = genai.Client(api_key=_KEY, http_options=types.HttpOptions(timeout=60000))
NO_THINK = types.ThinkingConfig(thinking_budget=0)  # about a second faster per call
BASE = (
    "You are Nova, a voice assistant. Your reply is spoken aloud: plain sentences, "
    "no markdown, no lists, no code blocks, under five sentences."
)


def _call(cl, contents, cfg):
    last = None
    for model in MODELS:
        for attempt in range(2):
            try:
                return cl.models.generate_content(model=model, contents=contents, config=cfg)
            except Exception as e:
                last, s = e, str(e)
                if "503" in s or "UNAVAILABLE" in s:
                    time.sleep(1.0)  # overloaded: retry once, then try the next model
                    continue
                if "429" in s or "RESOURCE_EXHAUSTED" in s or "404" in s or "NOT_FOUND" in s:
                    break  # out of quota or model missing: next model
                raise
    raise last


def run(history, text, tool=None, task=None):
    system = BASE + (" Task: " + task if task else "")
    contents = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["content"])],
        )
        for m in history
    ]
    contents.append(types.Content(role="user", parts=[types.Part(text=text)]))
    cfg = types.GenerateContentConfig(
        system_instruction=system, temperature=0.4, max_output_tokens=800, thinking_config=NO_THINK)
    return (_call(client, contents, cfg).text or "").strip()


def generate(prompt, system=None, search=False, image=None, max_tokens=1500, think=False):
    """One-shot generation for tools. search=True grounds the answer in Google Search."""
    parts = [types.Part(text=prompt)]
    if image:
        parts.insert(0, types.Part.from_bytes(data=image, mime_type="image/jpeg"))
    cfg = {"system_instruction": system or BASE, "temperature": 0.4, "max_output_tokens": max_tokens}
    if not think:
        cfg["thinking_config"] = NO_THINK
    if search:
        cfg["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    contents = [types.Content(role="user", parts=parts)]
    try:
        resp = _call(_long, contents, types.GenerateContentConfig(**cfg))
    except Exception:
        if not search:
            raise
        cfg.pop("tools")  # search grounding unavailable or over quota: answer without it
        resp = _call(_long, contents, types.GenerateContentConfig(**cfg))
    return (resp.text or "").strip()
