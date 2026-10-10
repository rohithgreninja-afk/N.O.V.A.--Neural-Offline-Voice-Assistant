import os
import re
import subprocess
import webbrowser

from config import CONFIG

APPS = {
    "chrome": "chrome", "browser": "chrome", "notepad": "notepad", "calculator": "calc",
    "terminal": "wt", "command prompt": "cmd", "powershell": "powershell",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "settings": "ms-settings:", "task manager": "taskmgr", "paint": "mspaint",
    "code": "code", "vs code": "code", "vscode": "code", "cursor": "cursor",
    "spotify": "spotify:", "docker": r"C:\Program Files\Docker\Docker\Docker Desktop.exe",
}
SITES = {
    "youtube": "https://www.youtube.com", "gmail": "https://mail.google.com",
    "github": "https://github.com", "google": "https://www.google.com",
    "maps": "https://maps.google.com", "claude": "https://claude.ai",
}


def open_app(name: str = "") -> str:
    key = re.sub(r"^(?:the|my)\s+", "", name.lower().strip())
    key = re.sub(r"\s+(?:app|application|please)$", "", key).strip()
    if key in SITES:
        webbrowser.open(SITES[key])
        return f"Opening {key}."
    target = {**APPS, **CONFIG.get("apps", {})}.get(key)
    if not target:
        return f"I don't know an app called {key}. You can add it under apps in config dot json."
    try:
        if target.endswith(":") or os.path.isabs(target):
            os.startfile(target)
        else:
            subprocess.Popen(["cmd", "/c", "start", "", target], creationflags=0x08000000)
    except OSError:
        return f"I couldn't open {key}."
    return f"Opening {key}."
