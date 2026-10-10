import ollama

from config import CONFIG
from tools import registry
from .tool_adapter import to_ollama

client = ollama.Client(host=CONFIG["models"]["ollama_host"])
MODEL = CONFIG["models"]["local_brain"]
SYSTEM = (
    "You are Nova, a voice assistant. Your replies are spoken aloud: "
    "plain sentences, no markdown, no lists, at most three sentences unless asked for more. "
    "After using a tool, tell the user the tool's actual result in one or two short sentences. "
    "For search results, summarize the answer in your own words. Never ask follow-up questions. "
    "You can chat, and you have tools for timers, reminders, volume, brightness, apps, weather, notes, calendar, "
    "web search, files, git, docker and more, but only when a tool was actually called. "
    "Never claim to have done something no tool did, and never invent data such as weather, news, prices, "
    "calendar events or emails. If a tool returned empty results, say so and do not guess or invent alternatives. "
    "If asked for something you cannot do, say so in one short sentence."
)


def _exec(name, args):
    try:
        return str(registry.call(name, args))
    except Exception as e:
        return f"Tool failed: {e}"


def run(history, text, tool=None, args=None):
    messages = [{"role": "system", "content": SYSTEM}] + history + [{"role": "user", "content": text}]
    tools = [to_ollama(registry.spec(tool))] if tool else None
    reply, called = "", False
    for _ in range(3):
        resp = client.chat(
            model=MODEL,
            messages=messages,
            tools=tools,
            options={"temperature": 0.2},
            keep_alive="30m",
        )
        msg = resp.message
        reply = (msg.content or "").strip()
        if msg.tool_calls:
            called = True
            messages.append(msg)
            for call in msg.tool_calls:
                name = call.function.name
                messages.append(
                    {"role": "tool", "content": _exec(name, dict(call.function.arguments)), "tool_name": name}
                )
        elif tool and not called:
            # The model skipped the routed tool. Run it with the router's args.
            called = True
            messages.append(
                {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": tool, "arguments": args or {}}}]}
            )
            messages.append({"role": "tool", "content": _exec(tool, args or {}), "tool_name": tool})
        else:
            return reply or "Done."
        tools = None
    return reply or "Done."
