# 01 — Brain Module Spec

## Files
- router.py       — phi4-mini: classifies intent, emits routing JSON
- local_brain.py  — qwen2.5:7b: tool calling + standard responses
- gemini_client.py — Gemini 2.0 Flash wrapper
- claude_client.py — Claude Haiku wrapper
- tool_adapter.py  — schema translation layer
- brain.py        — orchestrator, calls all of the above

## Router Contract (phi4-mini)
Input:  transcript (str) + last 3 turns (list)
Output: routing JSON only — no natural language

```json
{
  "tier": 1,
  "tool": "open_app" | null,
  "args": {"name": "chrome"} | null,
  "direct": "It is 3:45 PM." | null
}
```

- tier=1 + direct → return direct answer immediately, skip all other models
- tier=1 + tool   → execute tool locally, format result as response
- tier=2          → pass full transcript to local_brain.py
- tier=3          → pass to gemini_client or claude_client by tool name

## local_brain Contract (qwen2.5:7b)
Input:  transcript + full 8-turn history + tool definitions (Ollama format)
Output: either tool_call JSON or text response

## tool_adapter Responsibility
Translates ONE unified tool definition into three formats:
- Ollama:     {"type": "function", "function": {...}}
- Gemini:     {"function_declarations": [...]}
- Anthropic:  {"name":..., "description":..., "input_schema": {...}}

## Fallback Chain
Gemini fails → Claude Haiku
Claude fails  → local qwen2.5:7b
Both cloud fail → local qwen2.5:7b + log warning
