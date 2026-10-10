# 04 — Orchestration Spec

## State Machine (main.py)
States: IDLE → WAKE_DETECTED → LISTENING → PROCESSING → SPEAKING → IDLE

IDLE:           listener.py running, waiting for wake word
WAKE_DETECTED:  play ack sound, start mic capture
LISTENING:      record until silence or max duration (5s)
PROCESSING:     stt.py → brain.py → tool execution
SPEAKING:       tts.py plays response
ERROR:          log, speak error message, return to IDLE

## Conversation Memory
- Rolling 8-turn window stored in memory list
- Format: [{"role": "user"|"assistant", "content": str}]
- Passed with every brain call
- Trimmed to last 8 turns before each call

## Error Handling
- STT fails        → "I didn't catch that, please try again"
- Brain fails      → fallback tier, then local qwen2.5:7b
- Tool fails       → speak error, log traceback, return to IDLE
- Cloud timeout    → 5s timeout, fallback to local

## Logging
- logs/jarvis.log — all interactions with timestamps
- Format: [timestamp] STATE | input | model_used | tool_called | response
