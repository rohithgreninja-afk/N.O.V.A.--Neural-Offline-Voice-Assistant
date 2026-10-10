# Nova — Neural Offline Voice Assistant

A fully local, always-on voice assistant for Windows 11. Wakes up when you say **"Nova"**, understands natural speech, and uses a mix of local LLMs and Gemini for smarter tasks. No cloud dependency for basic commands.

## Demo capabilities
- "Nova, what time is it?" → instant, no network
- "Nova, set a timer for 10 minutes for pasta"
- "Nova, what's the weather in Mumbai?"
- "Nova, remind me at 6 pm to call mom"
- "Nova, git status in kronos"
- "Nova, research network intrusion detection systems"
- "Nova, what's on my screen?"
- "Nova, draft an email to Professor Rao about an extension"

Say **"quit"** to put Nova back to sleep.

---

## Hardware this was built on
- Laptop: RTX 4070 (8 GB VRAM), i9-14900HX, 32 GB RAM, Windows 11
- Raspberry Pi 5: planned for Phase 6 (always-on hub migration)

## Architecture

```
Speech → faster-whisper (CPU) → brain.py → Piper TTS (CPU) → Speaker
                                    │
              ┌─────────────────────┼──────────────────────┐
              │                     │                       │
         phi4-mini              qwen2.5:7b           Gemini Flash
         (router, CPU)         (chat + tools, GPU)   (research, vision,
                                                       writing, errors)
```

**Routing is deterministic by regex first, LLM fallback second.**
Most commands never hit an LLM at all.

## Stack

| Layer | Library | Notes |
|---|---|---|
| Wake | faster-whisper | Listens for the name "Nova" |
| STT | faster-whisper small.en | CPU, ~1s for short phrases |
| Router | phi4-mini via Ollama | CPU only, JSON output |
| Chat | qwen2.5:7b-q4_K_M via Ollama | GPU, ~4.5 GB VRAM |
| Cloud | Gemini 3.5 Flash | Free tier, fallback chain |
| TTS | piper-tts en_US-ryan-high | CPU streaming |
| Wake word (alt) | openWakeWord | hey_jarvis model, set mode to "oww" |

## Tools (22 total)

**Instant (no LLM):** time, date, weather, timers, reminders, volume, brightness, play/pause/skip, open apps/sites, git read, docker list, IP address, GPU status, clipboard, notes, calendar, help

**Local LLM (qwen):** web search summarized, files, chat

**Gemini:** deep research, step-by-step plans, grounded news/facts, describe screen, explain errors, draft emails, summarize documents

## Setup

### Prerequisites
- Python 3.11 — [python.org](https://www.python.org/downloads/)
- Ollama — [ollama.com](https://ollama.com)
- Gemini API key (free) — [aistudio.google.com](https://aistudio.google.com)

### Install

```powershell
git clone https://github.com/your-username/nova.git
cd nova
.\deploy\setup.ps1
```

The script pulls the two Ollama models (~7 GB total) and installs all Python dependencies.

### Configure

```powershell
copy config.example.json config.json
```

Open `config.json` and fill in:
- `apis.gemini_api_key` — your key from AI Studio
- `location.default_city` — your city for "what's the weather"
- `git.repo` — path to a git repo you want Nova to check

### Google Calendar and Gmail (optional)

Nova can read your Google Calendar and Gmail with read-only access.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a project
2. Enable **Gmail API** and **Google Calendar API** in the API library
3. Go to **APIs & Services → OAuth consent screen** → External → fill in app name (Nova) → save through all steps
4. Go to **Audience → Test users** → add your Gmail address
5. Go to **Credentials → Create Credentials → OAuth 2.0 Client ID** → Desktop app → Create → Download JSON
6. Rename the downloaded file to `credentials.json` and place it in the project root
7. Run Nova once and say "what's on my calendar today" — a browser tab opens for sign-in, click Allow
8. `token.json` is saved automatically and reused from then on

Both `credentials.json` and `token.json` are in `.gitignore` and will never be pushed.

Once connected you can say:
- "What's on my calendar today / tomorrow / this week"
- "Do I have any unread emails"
- "Check my inbox"
- "Search my email for X"
- "Read the latest email from X"



Download **en_US-ryan-high.onnx** and **en_US-ryan-high.onnx.json** from [rhasspy/piper-voices on HuggingFace](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ryan/high) and place both files in `models\`.

The piper binary is already included in the pip package — no separate download needed.

### Run

```powershell
.\.venv\Scripts\python.exe src\main.py          # voice mode (say "Nova")
.\.venv\Scripts\python.exe src\main.py --ptt    # push-to-talk (press Enter)
.\.venv\Scripts\python.exe src\main.py --text   # typed input, no microphone
.\.venv\Scripts\python.exe src\main.py --wake-test  # score meter for the hey_jarvis model
```

## Configuration reference

| Key | Default | Description |
|---|---|---|
| `wake_word.mode` | `"stt"` | `"stt"` = hear the name via Whisper. `"oww"` = use openWakeWord hey_jarvis model |
| `wake_word.name` | `"nova"` | Name Whisper listens for |
| `wake_word.threshold` | `0.5` | Detection threshold for oww mode |
| `voice.whisper_model` | `"small.en"` | Switch to `"medium"` for better accuracy on accented speech |
| `voice.mic_device` | `null` | `null` = default mic. Set to a device index if you have multiple |
| `location.default_city` | `"Bengaluru"` | Used when you ask for weather without a city |
| `apps` | `{}` | Add custom apps: `{"slack": "C:\\...\\slack.exe"}` |
| `git.repo` | path | Default repo for git commands with no project name |
| `files.roots` | `[]` | Extra folders Nova can browse |

## Adding apps

In `config.json` under `"apps"`, add any name-to-path mapping:

```json
"apps": {
  "slack": "C:\\Users\\you\\AppData\\Local\\slack\\slack.exe",
  "discord": "C:\\Users\\you\\AppData\\Local\\Discord\\app-1.0.9016\\Discord.exe"
}
```

Then say "Nova, open Slack."

## Project structure

```
src/
  main.py              state machine entry point
  config.py            config loader
  brain/
    brain.py           orchestrator
    router.py          regex + phi4-mini routing
    local_brain.py     qwen2.5 chat and tool calling
    gemini_client.py   Gemini API wrapper with retry/fallback
    tool_adapter.py    schema translation for Ollama
  voice/
    stt.py             faster-whisper transcription
    tts.py             Piper TTS playback
  listener/
    listener.py        mic stream, wake detection, VAD, recording
  tools/               one file per domain (22 tools)
deploy/
  setup.ps1            Windows setup script
docs/                  architecture and spec documents
tests/                 routing and tool tests
config.example.json    template — copy to config.json and fill in keys
```

## Known limitations
- **Wake word:** no pretrained "nova" openWakeWord model exists. In STT mode, background speech or a TV can trigger Nova. Switch to `mode: "oww"` for "hey jarvis" if this is a problem.
- **Calendar:** local JSON file only. Google Calendar integration is planned.
- **Reminders:** spoken aloud when due but no notification if Nova is not running.
- **Terminal:** read-only allowlist of safe commands. Destructive commands are rejected.
- **Gemini free tier:** may return rate-limit errors under heavy use. Nova falls back to lighter models automatically.

## Roadmap
- Phase 6: Raspberry Pi 5 migration (always-on hub, MQTT, Wyoming protocol)
- Phase 7: system tray icon, startup on login, barge-in interruption, Google Calendar sync

## License
MIT
