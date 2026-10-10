from datetime import datetime


def get_time(what: str = "time") -> str:
    now = datetime.now()
    if what == "date":
        return now.strftime("Today is %A, %B %d.").replace(" 0", " ")
    return now.strftime("It is %I:%M %p.").replace("It is 0", "It is ")
