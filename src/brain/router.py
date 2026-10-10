import json
import re

import ollama

from config import CONFIG
from tools import registry
from tools.timers import duration_seconds

client = ollama.Client(host=CONFIG["models"]["ollama_host"])
MODEL = CONFIG["models"]["router"]


def _r(p):
    return re.compile(p, re.I)


# The LLM router only handles free form phrasing. A pick is accepted only if its keyword guard matches.
GUARD = {
    "explain_error": _r(r"error|exception|traceback|fail|crash|bug|warning|not working|segfault"),
    "web_search": _r(r"\b(search|look up|google|online|web|internet)\b"),
    "search_synthesis": _r(r"\b(news|latest|recent|current|currently|today|who|price|score|result)\b"),
    "deep_research": _r(r"\b(research|investigate|in depth|detailed|deep)\b"),
    "complex_plan": _r(r"\b(plan|schedule|roadmap|itinerary|strategy)\b"),
    "summarize_document": _r(r"\b(summar|tl;?dr|shorten)"),
    "draft_email": _r(r"\b(e-?mail|mail)\b"),
    "describe_screenshot": _r(r"\b(screen|screenshot|monitor|display)\b"),
}
_tool_lines = "\n".join(f"- {n}: {registry.TOOLS[n]['description']}" for n in GUARD)
SYSTEM = f"""You route requests for a voice assistant. Reply with JSON only:
{{"tool": <tool name or null>, "args": {{}}}}

Tools:
{_tool_lines}

If no tool clearly fits, tool is null. Never invent a tool."""

EMPTY = {"tool": None, "args": {}, "answer": None}

_TIME = _r(
    r"\bwhat time is it\b|\bwhat('?s| is)?( the)?( current)? time(?: now| right now| please)?[?.!\s]*$"
    r"|\b(?:current|tell me the) time(?: now| please)?[?.!\s]*$")
_DATE = _r(
    r"\bwhat('?s| is)?( the)? date(?: today| is it)?[?.!\s]*$|\b(?:today'?s|the current) date\b"
    r"|\bwhat day (?:is it|is today)\b|\bwhich day is (?:it|today)\b")
_WEATHER = _r(r"\bweather\b|\btemperature\b|\bforecast\b|\bhow (hot|cold)\b")
_CITY = _r(r"\b(?:in|at|for)\s+([a-z][a-z .'-]{1,40}?)(?:\s+(?:today|now|right now|tomorrow|tonight|please)\b|[?.!\s]*$)")
_WX_FOLLOW = _r(r"^\W*(?:and|what about|how about)\W+(?:in\s+)?([a-z][a-z .'-]{1,40}?)[?.!\s]*$")
_EXPLAIN = _r(r"\b(?:explain|what does|what is|what's|why)\b.*\b(?:error|exception|traceback)\b")
_NOTE_ADD = _r(r"^\W*(?:please\s+)?(?:(?:note|no|know|write|jot)\s+down|note)\s+(.+?)[.!\s]*$")
_NOTE_ADD2 = _r(r"\b(?:add|make|take|save)\s+(?:a\s+)?note\s*(?:that|to|saying|:)?\s*(.+?)[.!\s]*$")
_NOTE_READ = _r(r"\b(?:read|show|list|check)\b.*\bnotes?\b|\bwhat notes\b|\bmy notes\b")
_HELP = _r(r"\bwhat can you do\b|\bwhat are your (?:features|abilities|commands|skills)\b|^\W*help\W*$|\bwhat do you do\b")
_SUMMARIZE = _r(r"\b(?:summari[sz]e|summary of|tl;?dr)\b")
_EMAIL = _r(r"\b(?:draft|write|compose)\b.*\be-?mail\b")
_SCREEN = _r(r"\bwhat(?:'s| is)?\s+on\s+(?:my\s+)?screen\b|\bdescribe\s+(?:my\s+|the\s+)?screen\b|\blook at\s+(?:my\s+)?screen\b|\bwhat am i looking at\b|\bscreenshot\b")
_DEEP = _r(r"\b(?:research|deep dive|investigate)\b")
_PLAN = _r(r"\b(?:make|create|build|draw up|give me|help me(?: with)?)\s+(?:an?\s+)?(?:\w+\s+)?(?:plan|roadmap|itinerary|study schedule)\b|\bplan\s+(?:my|an?|the|for)\b")
_SYNTH = _r(r"\b(?:latest|recent)\s+(?:news|updates?|developments?)\b|\bnews\b.*\b(?:on|about)\b|\bwhat'?s the latest\b|\bwho (?:won|is winning)\b|\bprice of\b|\bscore of\b")
_GIT = _r(r"\bgit\s+(status|log|branch|diff|push|pull|commit|add|reset|checkout|merge|stash)\b|\b(?:what|which) branch\b|\b(?:last|recent|latest) commits?\b|\buncommitted changes\b|\bgit\b.*\b(?:status|history)\b")
_LEAD = r"^\W*(?:(?:ok|okay|please|hey|can you|could you|would you)\W+)*"
_ACTION = _r(
    r"^\W*(?:(?:ok|okay|so|and|now|please|hey|can you|could you|would you|will you|i want you to)\W+)*"
    r"(?:set|remind|remove|delete|open|launch|turn|switch|power|shut|restart|play|send|schedule|book)\b")


def is_action(text):
    """Imperative commands for things Nova has no tool for (power, messaging, ...)."""
    return bool(_ACTION.match(text))


def _level(low):
    m = re.search(r"\b(\d{1,3})\s*(?:%|percent)?", low)
    return int(m.group(1)) if m else -1


def _dir(low):
    if re.search(r"\b(up|raise|increase|louder|higher|brighter|brighten|more)\b", low):
        return "up"
    if re.search(r"\b(down|lower|decrease|quieter|softer|dim|dimmer|less|reduce)\b", low):
        return "down"
    return ""


def _level_route(tool, low, hit):
    d, n = _dir(low), _level(low)
    if d:
        return hit(tool, action=d, level=n if n > 0 else 10)
    if n >= 0 and re.search(r"\b(?:set|to|at|percent|%)\b", low):
        return hit(tool, action="set", level=n)
    return hit(tool, action="get")


def _timer(t, low, hit):
    if re.search(r"\b(?:cancel|stop|delete|clear|remove)\b", low):
        return hit("set_timer", action="cancel")
    if re.search(r"\b(?:list|how long|how much|what timers|any timers|show)\b", low):
        return hit("set_timer", action="list")
    sec = duration_seconds(low)
    m = re.search(r"\b(?:minutes?|mins?|hours?|hrs?|seconds?|secs?)\s+(?:for|called|named)\s+(.+?)[.!?\s]*$", t, re.I)
    return hit("set_timer", action="set", seconds=sec, label=m.group(1) if m else "")


def _reminder(t, low, hit):
    if re.search(r"\b(?:cancel|delete|clear|remove)\b", low):
        return hit("set_timer", action="cancel")
    if re.search(r"\b(?:what|which|any|list|show|my)\b.*\breminders?\b", low) and not re.search(r"\bremind me\b", low):
        return hit("set_timer", action="list")
    m = re.search(r"\bremind me\s+(?:to\s+(?P<l1>.+?)\s+)?(?P<w>(?:in|at|on|tomorrow|tonight|today|this|next)\b.+?)(?:\s+to\s+(?P<l2>.+))?[.!?\s]*$", t, re.I)
    if not m:
        m = re.search(r"\breminder\s+(?:for|at)\s+(?P<w>.+?)(?:\s+to\s+(?P<l2>.+))?[.!?\s]*$", t, re.I)
    if m:
        g = m.groupdict()
        label = (g.get("l1") or g.get("l2") or "").strip()
        when = m.group("w")
        if re.match(r"in\b", when, re.I):
            sec = duration_seconds(when)
            if sec > 0:
                return hit("set_timer", action="set", seconds=sec, label=label, kind="reminder")
        return hit("set_timer", action="set", at=when, label=label, kind="reminder")
    m = re.search(r"\bremind me\s+(?:to\s+)?(.+?)[.!?\s]*$", t, re.I)
    return hit("set_timer", action="set", label=m.group(1) if m else "", kind="reminder")


def fast_route(text, last_tool=None):
    """Deterministic routing for common commands. Returns a route dict or None."""
    t = text.strip()
    low = t.lower()

    def hit(tool, _fast=True, **args):
        return {"tool": tool, "args": args, "answer": None, "fast": _fast}

    m = _NOTE_ADD.match(t) or _NOTE_ADD2.search(t)
    if m and not _NOTE_READ.search(t):
        return hit("notes", action="add", text=re.sub(r"^(?:to|that|saying)\s+", "", m.group(1), flags=re.I))
    if _WEATHER.search(t):
        c = _CITY.search(t)
        return hit("get_weather", city=c.group(1).strip() if c else "")
    if last_tool == "get_weather":
        c = _WX_FOLLOW.match(t)
        if c:
            return hit("get_weather", city=c.group(1).strip())
    if _HELP.search(t):
        return hit("help")
    if _EXPLAIN.search(t):
        return hit("explain_error", _fast=False, error=t)
    if re.search(r"\bremind(?:er)?s?\b", low):
        return _reminder(t, low, hit)
    if re.search(r"\btimers?\b", low):
        return _timer(t, low, hit)
    if _SUMMARIZE.search(t):
        if "clipboard" in low:
            src = "clipboard"
        else:
            s = re.search(r"(?:summari[sz]e|summary of)\s+(?:the\s+|my\s+)?(?:file\s+|document\s+|pdf\s+)?(.+?)[.!?\s]*$", t, re.I)
            src = s.group(1) if s else ""
        return hit("summarize_document", _fast=False, source=src)
    if _EMAIL.search(t):
        to = re.search(r"\bto\s+([A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*)?)", t)
        return hit("draft_email", _fast=False, about=t, to=to.group(1) if to else "")
    if _SCREEN.search(t):
        return hit("describe_screenshot", _fast=False, question=t)
    if _DEEP.search(t):
        return hit("deep_research", _fast=False, topic=t)
    if _PLAN.search(t):
        return hit("complex_plan", _fast=False, goal=t)
    if _SYNTH.search(t):
        return hit("search_synthesis", _fast=False, query=t)
    g = _GIT.search(t)
    if g:
        a = g.group(1) or ("branch" if "branch" in low else "log" if re.search(r"commit|history", low) else "status")
        rp = re.search(r"\b(?:in|for|of)\s+(?:the\s+)?([a-z0-9._-]+)(?:\s+(?:repo|repository|project|folder))?[.!?\s]*$", low)
        repo = rp.group(1) if rp and rp.group(1) not in {"it", "here", "this", "that", "my", "the", "git"} else ""
        return hit("git", action=a.lower(), repo=repo)
    if re.search(r"\bdocker\b|\bcontainers?\b|\bimages\b", low):
        s = re.search(r"\b(start|stop|restart)\b\s+(?:the\s+)?(?:docker\s+)?(?:container\s+)?([\w.-]+)", low)
        if s and s.group(2) not in {"docker", "desktop", "container", "containers", "the", "engine"}:
            return hit("docker", action=s.group(1), name=s.group(2))
        if re.search(r"\blogs?\b", low):
            n = re.search(r"\b(?:of|for|from)\s+(?:the\s+)?(?:container\s+)?([\w.-]+)", low)
            return hit("docker", action="logs", name=n.group(1) if n else "")
        if re.search(r"\bimages\b", low) and re.search(r"\bdocker\b", low):
            return hit("docker", action="images")
        if re.search(r"\b(?:running|list|show|status|ps|which|what)\b", low) and re.search(r"\bcontainers?\b|\bdocker\b", low):
            return hit("docker", action="ps")
    if re.search(r"\b(?:volume|mute|unmute|louder|quieter)\b", low) and not re.search(r"\bmic(?:rophone)?\b", low):
        if re.search(r"\bunmute\b", low):
            return hit("volume", action="unmute")
        if re.search(r"\bmute\b", low):
            return hit("volume", action="mute")
        return _level_route("volume", low, hit)
    if re.search(r"\b(?:brightness|brighter|dimmer|brighten|dim the screen)\b", low):
        return _level_route("brightness", low, hit)
    if re.search(r"^\W*(?:(?:ok|okay|please|hey)\W+)*(?:pause|resume)\b|\b(?:pause|resume)\s+(?:the\s+)?(?:music|song|video|playback|track)\b|\b(?:next|previous|skip)\s+(?:song|track)\b|\bskip\b|\bplay\s+(?:the\s+)?music\b|\bstop\s+(?:the\s+)?(?:music|song|playback)\b", low):
        a = "previous" if "previous" in low else "next" if re.search(r"next|skip", low) else "stop" if "stop" in low else "play_pause"
        return hit("media", action=a)
    p = re.match(_LEAD + r"play\s+(.+?)(?:\s+on\s+(?:youtube|spotify))?[.!?\s]*$", t, re.I)
    if p and p.group(1).lower() not in {"music", "some music", "the music", "a song", "song"}:
        return hit("media", action="play_pause", query=p.group(1))
    if re.search(r"\bclipboard\b", low):
        if re.search(r"\b(?:clear|empty)\b", low):
            return hit("clipboard", action="clear")
        c = re.search(r"\bcopy\s+(.+?)\s+to\s+(?:my\s+|the\s+)?clipboard", t, re.I)
        if c:
            txt = c.group(1)
            return hit("clipboard", action="write", text="__last__" if txt.lower() in {"that", "this", "it", "the answer", "the last answer"} else txt)
        return hit("clipboard", action="read")
    if re.match(_LEAD + r"copy\s+(?:that|this|the (?:last )?answer|it)\b", t, re.I):
        return hit("clipboard", action="write", text="__last__")
    f = re.search(r"\b([a-z0-9._-]+)\s+(?:folder|directory)\b", low)
    if f and f.group(1) not in {"the", "my", "a", "this", "that", "same"}:
        return hit("files", action="open" if re.search(r"\bopen\b", low) else "list", path=f.group(1))
    li = re.search(r"\b(?:what(?:'s| is| are)|list|show(?: me)?)\b.*?\b(?:in|inside|within)\s+(?:the\s+|my\s+)?(downloads|documents|desktop|pictures|music|videos|projects)\b", low)
    if li:
        return hit("files", action="list", path=li.group(1))
    if re.search(r"\b(?:file|document|pdf)\b", low):
        fd = re.search(r"\b(?:find|locate|where(?:'s| is))\b\s+(?:my\s+|the\s+)?(.+?)[.!?\s]*$", t, re.I)
        if fd:
            q = re.sub(r"\b(?:file|document|pdf|called|named)\b", " ", fd.group(1), flags=re.I).strip()
            return hit("files", action="find", query=q)
        rd = re.search(r"\bread\b.*?\bfile\b\s+(.+?)[.!?\s]*$", t, re.I)
        if rd:
            return hit("files", action="read", path=rd.group(1))
    if re.search(r"\bcalendar\b|\bagenda\b|\bappointments?\b|\bmeetings?\b|\bwhat do i have\b|\bmy events\b|\bschedule\b", low):
        w = "week" if re.search(r"\bweek\b", low) else "tomorrow" if "tomorrow" in low else "yesterday" if "yesterday" in low else "today"
        q = re.search(r"\b(?:about|with|titled?)\s+(?!this|next|the\s+week)(.+?)[?.!\s]*$", t, re.I)
        return hit("calendar", action="list", when=w, title=q.group(1) if q else "")
    if re.search(r"\b(?:e-?mails?|gmail|inbox|unread|my mail|my messages?)\b", low) and not re.search(r"\bdraft\b|\bwrite\b|\bcompose\b|\bsend\b", low):
        if re.search(r"\bimportant\b|\bpriority\b|\bprioritize\b", low):
            return hit("mail", action="search", query="is:important")
        if re.search(r"\bsearch\b|\bfind\b|\bfrom\b|\babout\b", low):
            q = re.search(r"(?:search|find|from|about)\s+(?:e-?mails?\s+)?(?:from\s+|about\s+)?(.+?)[?.!\s]*$", t, re.I)
            return hit("mail", action="search", query=q.group(1) if q else "")
        if re.search(r"\bread\b|\bopen\b|\bwhat does.+say\b|\bshow me\b", low):
            q = re.search(r"(?:from|about|re:?)\s+(.+?)[?.!\s]*$", t, re.I)
            return hit("mail", action="read", query=q.group(1) if q else "")
        if re.search(r"\blatest\b|\brecent\b|\bnew\b|\bshow\b|\blist\b|\bcheck\b|\bread\b", low):
            return hit("mail", action="inbox")
        return hit("mail", action="unread")
    if _DATE.search(t):
        return hit("get_time", what="date")
    if _TIME.search(t):
        return hit("get_time", what="time")
    if _NOTE_READ.search(t):
        return hit("notes", action="read")
    c = re.match(_LEAD + r"(?:run|execute)\s+(?:the\s+)?(?:command\s+)?(.+?)[.!?\s]*$", t, re.I)
    if c:
        return hit("terminal", command=c.group(1))
    if re.search(r"\bmy ip\b|\bip address\b", low):
        return hit("terminal", command="ipconfig")
    if re.search(r"\bgpu\b.*\b(?:usage|status|temp|temperature|memory)\b|\bnvidia[ -]smi\b", low):
        return hit("terminal", command="nvidia-smi")
    pg = re.match(r"^\W*ping\s+(\S+?)[.!?]*$", t, re.I)
    if pg:
        return hit("terminal", command=f"ping -n 2 {pg.group(1)}")
    s = re.match(_LEAD + r"(?:search(?:\s+(?:the\s+)?(?:web|internet|online))?(?:\s+for)?|google|look\s+up|look\s+for|web\s+search(?:\s+for)?)\s+(.+?)[.!?\s]*$", t, re.I)
    if s and not re.search(r"\byoutube\b|\byt\b", low):
        return hit("web_search", _fast=False, query=s.group(1))
    if re.search(r"\bwhatsapp\b", low):
        if re.search(r"\bsend\b|\bmessage\b|\btext\b|\bwrite\b|\btell\b", low):
            c = re.search(r"\b(?:to|message|text)\s+(?:my\s+)?([a-z][a-z ]{1,30}?)\s+(?:saying|that|to say|:)\s+(.+?)[.!?\s]*$", t, re.I)
            if c:
                return hit("whatsapp", action="send", contact=c.group(1).strip(), message=c.group(2).strip())
            cn = re.search(r"\b(?:to|message|text)\s+(?:my\s+)?([a-z][a-z ]{1,30}?)[.!?\s]*$", t, re.I)
            return hit("whatsapp", action="send", contact=cn.group(1).strip() if cn else "", message="")
        return hit("whatsapp", action="open")
    yt = re.search(r"\b(?:search|find|look up|play|open|watch)\b.*?\b(?:on\s+)?(?:youtube|yt)\b", low)
    if yt or re.search(r"^(?:youtube|yt)\b", low):
        q = re.search(r"\b(?:search|find|play|watch)\s+(.+?)\s+(?:on\s+)?(?:youtube|yt)[.!?\s]*$", t, re.I)
        if not q:
            q = re.search(r"\b(?:youtube|yt)\b.*?(?:for|:)\s+(.+?)[.!?\s]*$", t, re.I)
        return hit("youtube", query=q.group(1).strip() if q else "")
    o = re.match(_LEAD + r"(?:open|launch|start)\s+(?:up\s+)?(.+?)[.!?\s]*$", t, re.I)
    if o:
        return hit("open_app", name=o.group(1))
    return None


def route(text, history, last_tool=None):
    fast = fast_route(text, last_tool)
    if fast:
        return fast
    messages = [{"role": "system", "content": SYSTEM}] + history[-2:] + [{"role": "user", "content": text}]
    resp = client.chat(
        model=MODEL, messages=messages, format="json",
        options={"num_gpu": 0, "temperature": 0, "num_predict": 40, "num_ctx": 1024}, keep_alive="30m",
    )
    try:
        out = json.loads(resp.message.content)
    except (json.JSONDecodeError, TypeError):
        return dict(EMPTY)
    tool = out.get("tool")
    if tool not in GUARD or not GUARD[tool].search(text):
        tool = None
    args = out.get("args")
    return {"tool": tool, "args": args if isinstance(args, dict) else {}, "answer": None}
