import requests

from config import CONFIG

CODES = {
    0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast", 45: "foggy", 48: "foggy",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 61: "light rain", 63: "rain",
    65: "heavy rain", 71: "light snow", 73: "snow", 75: "heavy snow", 80: "rain showers",
    81: "rain showers", 82: "heavy rain showers", 95: "thunderstorms", 96: "thunderstorms",
    99: "thunderstorms",
}


ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "madras": "Chennai", "calcutta": "Kolkata"}


def get_weather(city: str = "") -> str:
    city = (city or CONFIG["location"]["default_city"]).strip()
    city = ALIASES.get(city.lower(), city)
    try:
        g = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 5}, timeout=6,
        ).json()
        if not g.get("results"):
            return f"I could not find {city}."
        p = max(g["results"], key=lambda r: r.get("population") or 0)
        c = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": p["latitude"], "longitude": p["longitude"], "timezone": "auto",
                "current": "temperature_2m,apparent_temperature,weather_code",
            },
            timeout=6,
        ).json()["current"]
    except Exception:
        return "I could not reach the weather service."
    desc = CODES.get(c["weather_code"], "unsettled")
    return (
        f"In {p['name']} it is {round(c['temperature_2m'])} degrees and {desc}, "
        f"feels like {round(c['apparent_temperature'])}."
    )
