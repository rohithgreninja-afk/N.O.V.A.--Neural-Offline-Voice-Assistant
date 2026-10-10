import os
import re
import subprocess
import webbrowser

from config import CONFIG

APPS = {
    "chrome": "chrome", "notepad": "notepad", "calculator": "calc",
    "terminal": "wt", "command prompt": "cmd", "powershell": "powershell",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "settings": "ms-settings:", "task manager": "taskmgr", "paint": "mspaint",
    "code": "code", "vs code": "code", "vscode": "code", "cursor": "cursor",
    "spotify": "spotify:",
}
SITES = {
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "google": "https://www.google.com",
    "maps": "https://maps.google.com",
    "claude": "https://claude.ai",
    "calendar": "https://calendar.google.com",
    "mail": "https://mail.google.com",
}
# Sites that should always open in Opera GX
OPERA_SITES = {"youtube", "gmail", "mail", "calendar", "google", "maps"}
_OPERA = None


def _opera_path():
    global _OPERA
    if _OPERA is None:
        _OPERA = CONFIG.get("apps", {}).get("opera gx") or CONFIG.get("apps", {}).get("opera") or ""
    return _OPERA


def _open_url(url, site_key=""):
    opera = _opera_path()
    if opera and site_key in OPERA_SITES and os.path.exists(opera):
        subprocess.Popen([opera, url], creationflags=0x08000000)
    else:
        webbrowser.open(url)


def open_app(name: str = "") -> str:
    key = re.sub(r"^(?:the|my)\s+", "", name.lower().strip())
    key = re.sub(r"\s+(?:app|application|website|site|page|please)$", "", key).strip()
    if key in SITES:
        _open_url(SITES[key], key)
        return f"Opening {key}."
    target = {**APPS, **CONFIG.get("apps", {})}.get(key)
    if not target:
        return f"I don't know an app called {key}. You can add it under apps in config dot json."
    try:
        if target.startswith("http"):
            _open_url(target, key)
        elif target.endswith(":") or os.path.isabs(target):
            os.startfile(target)
        else:
            subprocess.Popen(["cmd", "/c", "start", "", target], creationflags=0x08000000)
    except OSError:
        return f"I couldn't open {key}."
    return f"Opening {key}."
