import io

from . import util


def describe_screenshot(question: str = "") -> str:
    from PIL import ImageGrab

    from brain import gemini_client

    im = ImageGrab.grab().convert("RGB")
    im.thumbnail((1280, 1280))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    prompt = (question or "Describe what is on this screen.") + (
        "\nAnswer about this screenshot in at most four plain spoken sentences. No markdown."
    )
    text = gemini_client.generate(
        prompt, system="You are Nova, a voice assistant that can see the user's screen.",
        image=buf.getvalue(), max_tokens=600)
    return util.short(text, 5)
