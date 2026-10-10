from . import util

SYSTEM = "You are Nova, a careful research and planning assistant."
FORMAT = (
    "\n\nFormat: first a plain spoken summary of 3 sentences with no markdown, then a line containing "
    "only ---, then the full detailed write up in markdown."
)


def _report(task, search, label, folder):
    from brain import gemini_client

    text = gemini_client.generate(task + FORMAT, system=SYSTEM, search=search, max_tokens=3000)
    head, sep, _ = text.partition("\n---")
    spoken = util.short(head if sep else text, 4)
    path = util.save(folder, label, text.replace("\n---\n", "\n\n", 1))
    return f"{spoken} I saved the full write up as {path.name} in the data folder."


def deep_research(topic: str = "") -> str:
    task = (
        f"Research this using current web sources: {topic}. Cover the key concepts, how it works, "
        "what I can practically do or build with it, and caveats."
    )
    return _report(task, True, topic, "research")


def complex_plan(goal: str = "") -> str:
    task = f"Create a practical step by step plan for: {goal}. Include phases, rough timings and the first three actions."
    return _report(task, False, goal, "plans")


def search_synthesis(query: str = "") -> str:
    from brain import gemini_client

    text = gemini_client.generate(
        query, system="You are Nova. Answer using current web information in at most four plain spoken sentences. "
        "No markdown. Say so if sources disagree.", search=True, max_tokens=800)
    return util.short(text, 5)
