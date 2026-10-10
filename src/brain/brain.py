import sys

import pyperclip

from config import CONFIG
from tools import registry
from . import gemini_client, local_brain, router

MAX_MSGS = CONFIG["memory"]["max_turns"] * 2
CANT = "I can't do that yet. Ask me what I can do for the full list."
history = []
_last_tool = None


def _log(msg):
    print(f"[brain] {msg}", file=sys.stderr)


def _cloud(name, text, args):
    spec = registry.TOOLS[name]
    try:
        if spec["fn"]:
            main = spec.get("main")
            if main and not args.get(main):
                args[main] = text
            return registry.call(name, args)
        if name == "explain_error" and "clipboard" in text.lower():
            text += "\n" + pyperclip.paste()[:2000]
        return gemini_client.run(history, text, name, spec["description"])
    except Exception as e:
        _log(f"gemini failed: {e}")
        if spec["fn"]:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                return "I've hit the Gemini usage limit for now. Try again in a minute."
            return "Gemini is busy right now. Try again in a moment."
        return local_brain.run(history, text)


def handle(text):
    global _last_tool
    r = router.route(text, history, _last_tool)
    name, tier = r["tool"], registry.tier_of(r["tool"])
    args = dict(r["args"])
    _last_tool = name
    _log(f"route={name} tier={tier}")
    try:
        if name and (r.get("fast") or tier == "SIMPLE"):
            if name == "clipboard" and args.get("text") == "__last__":
                args["text"] = history[-1]["content"] if history else ""
            reply = registry.call(name, args)
        elif tier == "LOCAL":
            reply = local_brain.run(history, text, name, args)
        elif tier == "GEMINI":
            reply = _cloud(name, text, args)
        elif router.is_action(text):
            reply = CANT
        else:
            reply = local_brain.run(history, text)
    except Exception as e:
        _log(f"error: {e}")
        reply = "Sorry, something went wrong."
    history.append({"role": "user", "content": text})
    history.append({"role": "assistant", "content": reply})
    del history[:-MAX_MSGS]
    return reply
