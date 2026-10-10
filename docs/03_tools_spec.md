# 03 — Tools Spec

## Registry (tools/registry.py)
Single source of truth for all tool definitions.
Each tool exported as a dict with unified schema:
{
  "name": str,
  "description": str,
  "parameters": { JSON Schema object }
}
tool_adapter.py converts this to Ollama / Gemini / Anthropic format.

## Tool Domains
| File | Tools |
|------|-------|
| system.py    | open_app, volume, brightness, get_time, system_stats |
| search.py    | web_search |
| clipboard.py | read_clipboard, write_clipboard |
| files.py     | find_file, open_file |
| terminal.py  | run_command, git_command, docker_command |
| email.py     | read_emails, draft_email, send_email |
| calendar.py  | get_events, add_event |
| media.py     | media_control |
| vision.py    | describe_screenshot |
| notes.py     | add_note, search_notes |

## Tier Assignments (from config.json)
SIMPLE: open_app, set_timer, get_time, get_weather, volume, brightness
LOCAL:  web_search, clipboard, terminal, git, docker, notes, files, media, calendar
GEMINI: deep_research, complex_plan, search_synthesis
CLAUDE: describe_screenshot, explain_error, draft_email, summarize_document

## Tool Execution Flow
1. Brain selects tool + args
2. brain.py looks up tool name in tier config
3. Routes to correct backend for response generation
4. Executes tool locally with returned args
5. Formats result as natural language for TTS
