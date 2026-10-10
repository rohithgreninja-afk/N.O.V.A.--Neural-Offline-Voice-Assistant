import ctypes
import webbrowser
from urllib.parse import quote_plus


def _endpoint():
    from pycaw.pycaw import AudioUtilities

    return AudioUtilities.GetSpeakers().EndpointVolume


def volume(action: str = "get", level: int = -1) -> str:
    ep = _endpoint()
    cur = round(ep.GetMasterVolumeLevelScalar() * 100)
    a = (action or "get").lower()
    step = level if level and level > 0 else 10
    if a == "mute":
        ep.SetMute(1, None)
        return "Muted."
    if a == "unmute":
        ep.SetMute(0, None)
        return "Unmuted."
    if a == "up":
        new = min(100, cur + step)
    elif a == "down":
        new = max(0, cur - step)
    elif a == "set" and 0 <= level <= 100:
        new = level
    else:
        return f"Volume is {cur} percent."
    ep.SetMasterVolumeLevelScalar(new / 100, None)
    ep.SetMute(0, None)
    return f"Volume {new} percent."


def brightness(action: str = "get", level: int = -1) -> str:
    try:
        import screen_brightness_control as sbc

        cur = sbc.get_brightness()[0]
        a = (action or "get").lower()
        step = level if level and level > 0 else 10
        if a == "up":
            new = min(100, cur + step)
        elif a == "down":
            new = max(0, cur - step)
        elif a == "set" and 0 <= level <= 100:
            new = level
        else:
            return f"Brightness is {cur} percent."
        sbc.set_brightness(new)
        return f"Brightness {new} percent."
    except Exception:
        return "I couldn't change the brightness on this display."


KEYS = {"play_pause": 0xB3, "pause": 0xB3, "play": 0xB3, "resume": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2}


def media(action: str = "play_pause", query: str = "") -> str:
    if query:
        from .apps import _open_url
        url = "https://www.youtube.com/results?search_query=" + quote_plus(query)
        _open_url(url, "youtube")
        return f"Searching YouTube for {query}."
    vk = KEYS.get((action or "").lower())
    if not vk:
        return "I can play, pause, skip to the next track or go back."
    ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
    return {"next": "Next track.", "previous": "Previous track.", "stop": "Stopped."}.get(action, "Done.")
