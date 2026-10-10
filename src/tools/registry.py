import inspect

from config import CONFIG
from . import apps, clock, events, files, gcalendar, gmail, notes, research, shell, system, timers, vision, weather, web, writing
HELP = (
    "I can set timers and reminders, control volume and brightness, open apps including WhatsApp and YouTube, "
    "check the weather, take notes, check your Google Calendar and Gmail, search the web, check git and docker, "
    "browse your folders, read your clipboard, summarize documents, draft emails, describe your screen, "
    "research topics and make plans."
)


def _p(**props):
    return {"type": "object", "properties": props}


def _s(desc=""):
    return {"type": "string", "description": desc}


def _i(desc=""):
    return {"type": "integer", "description": desc}


# main: the argument that receives the raw user text when the router did not extract one
TOOLS = {
    "get_time": {"description": "Tell the current time or date. Only for clock and calendar questions.",
                 "parameters": _p(what={"type": "string", "enum": ["time", "date"]}), "fn": clock.get_time},
    "get_weather": {"description": "Current weather and temperature for a city.",
                    "parameters": _p(city=_s()), "fn": weather.get_weather},
    "set_timer": {"description": "Set, list or cancel timers and reminders.",
                  "parameters": _p(action={"type": "string", "enum": ["set", "list", "cancel"]}, seconds=_i(),
                                   label=_s(), at=_s("clock time for a reminder")), "fn": timers.set_timer},
    "open_app": {"description": "Open an application, website, WhatsApp or YouTube.", "parameters": _p(name=_s()), "fn": apps.open_app},
    "whatsapp": {"description": "Open WhatsApp or send a message to a contact.",
                 "parameters": _p(action={"type": "string", "enum": ["open", "send"]},
                                  contact=_s("contact name or phone number"), message=_s()),
                 "fn": apps.whatsapp},
    "youtube": {"description": "Search YouTube or open it.",
                "parameters": _p(query=_s()), "fn": apps.youtube_search, "main": "query"},
    "volume": {"description": "Change or read the system volume.",
               "parameters": _p(action={"type": "string", "enum": ["up", "down", "set", "mute", "unmute", "get"]},
                                level=_i()), "fn": system.volume},
    "brightness": {"description": "Change or read the screen brightness.",
                   "parameters": _p(action={"type": "string", "enum": ["up", "down", "set", "get"]}, level=_i()),
                   "fn": system.brightness},
    "help": {"description": "Say what Nova can do.", "parameters": _p(), "fn": lambda: HELP},
    "web_search": {"description": "Search the web and return result snippets.",
                   "parameters": _p(query=_s()), "fn": web.web_search, "main": "query"},
    "clipboard": {"description": "Read, write or clear the clipboard.",
                  "parameters": _p(action={"type": "string", "enum": ["read", "write", "clear"]}, text=_s()),
                  "fn": web.clipboard},
    "terminal": {"description": "Run a safe read only terminal command.", "parameters": _p(command=_s()),
                 "fn": shell.terminal},
    "git": {"description": "Read git status, log, branch or diff.",
            "parameters": _p(action={"type": "string", "enum": ["status", "log", "branch", "diff"]}, repo=_s("project name")),
            "fn": shell.git},
    "docker": {"description": "List docker containers or images, start, stop, restart or read logs.",
               "parameters": _p(action={"type": "string", "enum": ["ps", "images", "start", "stop", "restart", "logs"]},
                                name=_s()), "fn": shell.docker},
    "notes": {"description": "Save a note or read back recent notes.",
              "parameters": _p(action={"type": "string", "enum": ["add", "read"]}, text=_s("note text, for add")),
              "fn": notes.notes},
    "files": {"description": "List, find, read or open files and folders.",
              "parameters": _p(action={"type": "string", "enum": ["list", "find", "read", "open"]}, path=_s(),
                               query=_s()), "fn": files.files},
    "media": {"description": "Play, pause, skip media, or search YouTube.",
              "parameters": _p(action={"type": "string", "enum": ["play_pause", "next", "previous", "stop"]},
                               query=_s()), "fn": system.media},
    "calendar": {"description": "Check Google Calendar — list events for today, tomorrow or this week.",
                 "parameters": _p(action={"type": "string", "enum": ["list"]}, title=_s(), when=_s()),
                 "fn": gcalendar.calendar},
    "mail": {"description": "Check Gmail — unread count, latest inbox, search or read an email.",
             "parameters": _p(action={"type": "string", "enum": ["unread", "inbox", "search", "read"]},
                              query=_s(), count=_i()),
             "fn": gmail.mail},
    "deep_research": {"description": "Research a topic on the web and summarize it.",
                      "parameters": _p(topic=_s()), "fn": research.deep_research, "main": "topic"},
    "complex_plan": {"description": "Make a step by step plan for a goal.",
                     "parameters": _p(goal=_s()), "fn": research.complex_plan, "main": "goal"},
    "search_synthesis": {"description": "Answer a question needing current web information.",
                         "parameters": _p(query=_s()), "fn": research.search_synthesis, "main": "query"},
    "describe_screenshot": {"description": "Look at the screen and answer a question about it.",
                            "parameters": _p(question=_s()), "fn": vision.describe_screenshot, "main": "question"},
    "explain_error": {"description": "Explain an error message or stack trace in plain words and suggest the likely fix.",
                      "parameters": _p(error=_s()), "fn": None},
    "draft_email": {"description": "Draft an email and copy it to the clipboard.",
                    "parameters": _p(about=_s(), to=_s()), "fn": writing.draft_email, "main": "about"},
    "summarize_document": {"description": "Summarize a file or the clipboard.",
                           "parameters": _p(source=_s()), "fn": writing.summarize_document},
}


def tier_of(name):
    for tier, names in CONFIG["tools"].items():
        if name in names:
            return tier.removesuffix("_TOOLS")
    return None


def spec(name):
    t = TOOLS[name]
    return {"name": name, "description": t["description"], "parameters": t["parameters"]}


def call(name, args):
    fn = TOOLS[name]["fn"]
    allowed = inspect.signature(fn).parameters
    return fn(**{k: v for k, v in (args or {}).items() if k in allowed})
