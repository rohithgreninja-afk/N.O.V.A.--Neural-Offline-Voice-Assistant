"""
Nova system tray app.
Run with pythonw.exe to stay in the tray with no console window.
Double-click the icon to start/stop Nova in voice mode.
Right-click for the full menu.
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
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg = (30, 120, 200) if running else (30, 30, 50)
    d.ellipse([0, 0, size - 1, size - 1], fill=bg)
    # Draw N using lines
    lw, pad = 5, 14
    pts = [(pad, pad), (pad, size - pad), (pad, pad), (size - pad, size - pad),
           (size - pad, pad), (size - pad, size - pad)]
    for i in range(0, len(pts), 2):
        d.line([pts[i], pts[i + 1]], fill="white", width=lw)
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
        _proc = subprocess.Popen(args, creationflags=subprocess.CREATE_NEW_CONSOLE)
    if _icon_ref:
        _icon_ref.icon = _make_icon(running=True)
        _icon_ref.title = "Nova — Running"


def _stop():
    global _proc
    with _lock:
        if _proc and _proc.poll() is None:
            _proc.terminate()
            _proc = None
    if _icon_ref:
        _icon_ref.icon = _make_icon(running=False)
        _icon_ref.title = "Nova"


def _toggle(icon, item=None):
    if _is_running():
        _stop()
    else:
        _start()


def _status_label(item):
    return "● Running" if _is_running() else "○ Stopped"


def main():
    global _icon_ref

    menu = pystray.Menu(
        pystray.MenuItem(_status_label, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Start — voice mode", lambda i, it: _start()),
        pystray.MenuItem("Start — push to talk", lambda i, it: _start("ptt")),
        pystray.MenuItem("Start — text mode", lambda i, it: _start("text")),
        pystray.MenuItem("Stop Nova", lambda i, it: _stop()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", lambda i, it: (_stop(), i.stop())),
    )

    icon = pystray.Icon(
        name="Nova",
        icon=_make_icon(running=False),
        title="Nova",
        menu=menu,
    )
    icon.default_action = _toggle
    _icon_ref = icon
    icon.run()


if __name__ == "__main__":
    main()
