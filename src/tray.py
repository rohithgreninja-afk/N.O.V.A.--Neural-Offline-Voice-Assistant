"""
Nova system tray — thin launcher only. No brain imports.
Run with pythonw.exe (no console window).
Double-click icon to start/stop voice mode. Right-click for menu.
"""
import subprocess
import sys
import threading
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
MAIN = ROOT / "src" / "main.py"

_proc = None
_lock = threading.Lock()
_icon_ref = None


def _make_icon(running=False):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, 63, 63], fill=(30, 120, 200) if running else (30, 30, 50))
    lw, p = 5, 14
    d.line([(p, p), (p, 64 - p)], fill="white", width=lw)
    d.line([(64 - p, p), (64 - p, 64 - p)], fill="white", width=lw)
    d.line([(p, p), (64 - p, 64 - p)], fill="white", width=lw)
    return img


def _is_running():
    return _proc is not None and _proc.poll() is None


def _start(mode=""):
    global _proc
    with _lock:
        if _is_running():
            return
        args = [str(PYTHON), str(MAIN)]
        if mode:
            args.append(f"--{mode}")
        _proc = subprocess.Popen(
            args,
            cwd=str(ROOT),
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
    if _icon_ref:
        _icon_ref.icon = _make_icon(True)
        _icon_ref.title = "Nova — Running"


def _stop():
    global _proc
    with _lock:
        if _proc and _proc.poll() is None:
            _proc.terminate()
        _proc = None
    if _icon_ref:
        _icon_ref.icon = _make_icon(False)
        _icon_ref.title = "Nova"


def _toggle(icon, item=None):
    if _is_running():
        _stop()
    else:
        _start()


def _status(item):
    return "● Running" if _is_running() else "○ Stopped"


def main():
    global _icon_ref
    menu = pystray.Menu(
        pystray.MenuItem(_status, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Start  —  voice", lambda i, it: _start()),
        pystray.MenuItem("Start  —  push to talk", lambda i, it: _start("ptt")),
        pystray.MenuItem("Start  —  text mode", lambda i, it: _start("text")),
        pystray.MenuItem("Stop", lambda i, it: _stop()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", lambda i, it: (_stop(), i.stop())),
    )
    icon = pystray.Icon("Nova", _make_icon(False), "Nova", menu)
    icon.default_action = _toggle
    _icon_ref = icon
    icon.run()


if __name__ == "__main__":
    main()
