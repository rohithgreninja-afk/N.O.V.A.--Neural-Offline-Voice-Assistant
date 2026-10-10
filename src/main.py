import argparse
import re
import time
from enum import Enum, auto

from config import CONFIG

MODE = CONFIG["wake_word"].get("mode", "stt")  # "stt": say the name. "oww": old "hey jarvis" model
NAME = CONFIG["wake_word"].get("name", "nova").title()
NAMES = r"(?:nova|noba|novah|nuva|nover|novo|noah|jarvis|javis|jarves|jervis|travis)"
WAKE_PREFIX = re.compile(rf"^\W*(?:(?:hey|hi|hello|ok|okay)\W+)?{NAMES}\b\W*", re.I)
DONE = re.compile(r"^\W*(?:quit|quick|quits|exit|go to sleep|sleep|stop listening|goodbye|bye bye)\W*$", re.I)


class S(Enum):
    IDLE = auto()
    LISTENING = auto()
    THINKING = auto()
    SPEAKING = auto()


def warm_up():
    from brain import local_brain, router
    from tools import timers

    print("Warming up models...")
    timers.restore()
    router.route("hi", [])
    local_brain.client.chat(
        model=local_brain.MODEL,
        messages=[{"role": "user", "content": "hi"}],
        options={"num_predict": 1},
        keep_alive="30m",
    )


def text_loop():
    from brain import brain

    print("Text mode. Type 'quit' to exit.")
    while True:
        text = input("You: ").strip()
        if text.lower() in ("quit", "exit"):
            return
        if text:
            t = time.time()
            print(f"{NAME}: {brain.handle(text)}  ({time.time() - t:.1f}s)")


def wait_for_name(listener, stt):
    """Listen to speech and return what was said after the name, or '' if only the name was said."""
    listener.flush()
    while True:
        audio = listener.record_utterance()
        if audio is None:
            continue
        heard = stt.transcribe(audio)
        m = WAKE_PREFIX.match(heard)
        if m:
            return heard[m.end():].strip()


def voice_loop(ptt):
    from brain import brain
    from listener import listener
    from voice import stt, tts

    print("Loading speech models...")
    stt.load()
    tts.load()
    state, text, reply, retries, followup = S.IDLE, "", "", 0, False
    while True:
        if state is S.IDLE:
            retries, followup = 0, False
            if ptt:
                input("Press Enter to talk...")
                listener.flush()
            elif MODE == "oww":
                print("Waiting for 'hey jarvis'...")
                listener.wait_for_wake()
            else:
                print(f"Waiting for '{NAME}'...")
                text = wait_for_name(listener, stt)
                if text:  # name and command in one breath
                    print(f"You: {text}")
                    state = S.THINKING
                    continue
            listener.beep()
            state = S.LISTENING
        elif state is S.LISTENING:
            t0 = time.time()
            audio = listener.record_utterance()
            if audio is None:  # silence: stay on in a conversation, otherwise back to waiting
                state = S.LISTENING if followup else S.IDLE
                continue
            t1 = time.time()
            heard = stt.transcribe(audio)
            print(f"[time] record {t1 - t0:.1f}s  stt {time.time() - t1:.1f}s")
            text = WAKE_PREFIX.sub("", heard).strip()
            if DONE.match(text):
                tts.speak("Okay, going to sleep.")
                state = S.IDLE
            elif text:
                print(f"You: {text}")
                state = S.THINKING
            elif heard and retries < 1 and not followup:  # only the name was heard
                retries += 1
            else:
                state = S.LISTENING if followup else S.IDLE
        elif state is S.THINKING:
            t = time.time()
            reply = brain.handle(text)
            print(f"{NAME}: {reply}  ({time.time() - t:.1f}s)")
            state = S.SPEAKING
        elif state is S.SPEAKING:
            tts.speak(reply)
            time.sleep(0.4)   # let speaker resonance die out before mic opens
            listener.flush()
            print("(listening, say 'quit' to go back to sleep)")
            followup = True
            state = S.LISTENING


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", action="store_true", help="typed input, no voice")
    ap.add_argument("--ptt", action="store_true", help="press Enter instead of the wake word")
    ap.add_argument("--wake-test", action="store_true", help="live score meter for the old hey jarvis model")
    args = ap.parse_args()
    try:
        if args.wake_test:
            from listener import listener

            listener.wake_test()
        else:
            warm_up()
            text_loop() if args.text else voice_loop(args.ptt)
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")
