import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from brain import router  # noqa: E402

# (utterance, expected tool, expected args subset). tool None means: must NOT be fast routed.
CASES = [
    ("What time is it?", "get_time", {"what": "time"}),
    ("What's the weather in Mumbai?", "get_weather", {"city": "Mumbai"}),
    ("Set a timer for 5 minutes", "set_timer", {"action": "set", "seconds": 300}),
    ("Set a timer for 1 hour 30 minutes", "set_timer", {"seconds": 5400}),
    ("set a timer for ten minutes for pasta", "set_timer", {"seconds": 600, "label": "pasta"}),
    ("how long is left on the timer", "set_timer", {"action": "list"}),
    ("cancel the timer", "set_timer", {"action": "cancel"}),
    ("Remind me in 10 minutes to call mom", "set_timer", {"seconds": 600, "label": "call mom", "kind": "reminder"}),
    ("Remind me to call mom in 10 minutes", "set_timer", {"seconds": 600, "label": "call mom"}),
    ("Remind me at 5 pm to submit the report", "set_timer", {"at": "at 5 pm", "label": "submit the report"}),
    ("Remind me tomorrow at 9 am to buy milk", "set_timer", {"label": "buy milk"}),
    ("Can you set a reminder for 10 a.m.", "set_timer", {"kind": "reminder"}),
    ("what reminders do I have", "set_timer", {"action": "list"}),
    ("Turn the volume up", "volume", {"action": "up"}),
    ("set volume to 40 percent", "volume", {"action": "set", "level": 40}),
    ("volume down by 20", "volume", {"action": "down", "level": 20}),
    ("mute", "volume", {"action": "mute"}),
    ("what's the volume", "volume", {"action": "get"}),
    ("set brightness to 60", "brightness", {"action": "set", "level": 60}),
    ("make the screen brighter", "brightness", {"action": "up"}),
    ("pause the music", "media", {"action": "play_pause"}),
    ("next song", "media", {"action": "next"}),
    ("play Believer by Imagine Dragons", "media", {"query": "Believer by Imagine Dragons"}),
    ("open Chrome", "open_app", {"name": "Chrome"}),
    ("launch the calculator", "open_app", {"name": "the calculator"}),
    ("open the projects folder", "files", {"action": "open", "path": "projects"}),
    ("what's in my downloads folder", "files", {"action": "list", "path": "downloads"}),
    ("Okay, access projects folder in C drive and tell me what are the folders present in it.", "files", {"path": "projects"}),
    ("find the file named resume", "files", {"action": "find", "query": "resume"}),
    ("what's on my clipboard", "clipboard", {"action": "read"}),
    ("copy that to my clipboard", "clipboard", {"action": "write", "text": "__last__"}),
    ("copy that", "clipboard", {"action": "write", "text": "__last__"}),
    ("clear my clipboard", "clipboard", {"action": "clear"}),
    ("git status", "git", {"action": "status"}),
    ("which branch am I on", "git", {"action": "branch"}),
    ("show me the last commits", "git", {"action": "log"}),
    ("git push", "git", {"action": "push"}),
    ("what docker containers are running", "docker", {"action": "ps"}),
    ("docker images", "docker", {"action": "images"}),
    ("restart the container postgres", "docker", {"action": "restart", "name": "postgres"}),
    ("run ipconfig", "terminal", {"command": "ipconfig"}),
    ("what's my IP address", "terminal", {"command": "ipconfig"}),
    ("check GPU usage", "terminal", {"command": "nvidia-smi"}),
    ("what's on my calendar today", "calendar", {"action": "list", "when": "today"}),
    ("what do I have this week", "calendar", {"action": "list", "when": "week"}),
    ("add dentist appointment tomorrow at 3 pm", "calendar", {"action": "add"}),
    ("search the web for best mechanical keyboards", "web_search", {"query": "best mechanical keyboards"}),
    ("google python decorators", "web_search", {"query": "python decorators"}),
    ("what's the latest news about SpaceX", "search_synthesis", {}),
    ("research network intrusion detection systems", "deep_research", {}),
    ("make me a study plan for exams", "complex_plan", {}),
    ("what's on my screen", "describe_screenshot", {}),
    ("summarize my clipboard", "summarize_document", {"source": "clipboard"}),
    ("summarize the file report.pdf", "summarize_document", {"source": "report.pdf"}),
    ("draft an email to Rahul about the project deadline", "draft_email", {"to": "Rahul"}),
    ("explain this error KeyError name", "explain_error", {}),
    ("what can you do", "help", {}),
    ("note down buy milk", "notes", {"action": "add", "text": "buy milk"}),
    ("read my notes", "notes", {"action": "read"}),
    # must NOT be hijacked
    ("What is the time complexity of quicksort?", None, {}),
    ("What's the capital of France?", None, {}),
    ("Tell me a joke", None, {}),
    ("No, I meant Delhi", None, {}),
    ("What does the open function do in Python?", None, {}),
    ("Power Down", None, {}),
    ("what's in a name", None, {}),
]

bad = 0
for text, tool, args in CASES:
    r = router.fast_route(text)
    got = r["tool"] if r else None
    ok = got == tool and all(r["args"].get(k) == v for k, v in args.items()) if r else tool is None
    if not ok:
        bad += 1
        print(f"FAIL  {text!r}\n      want {tool} {args}\n      got  {r['tool'] if r else None} {r['args'] if r else ''}")
print(f"\n{len(CASES) - bad}/{len(CASES)} routed correctly")
