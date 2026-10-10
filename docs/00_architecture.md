# 00 — System Architecture

## Hardware
- Laptop: RTX 4070 (8GB VRAM, ~6GB usable), i9-14900HX, 32GB RAM, Windows 11
- Pi 5: deferred to Phase 6

## Pipeline
```
OpenWakeWord (CPU)
      ↓
faster-whisper medium (CPU)
      ↓
brain.py — three-tier router
      ↓              ↓                    ↓
phi4-mini       qwen2.5:7b         Gemini Flash / Claude Haiku
(GPU ~2.5GB)   (GPU ~4.5GB)              (cloud)
      ↓
Tool execution (always local)
      ↓
Piper TTS (CPU)
```

## Brain Routing — Deterministic by tool name
| Tier | Model | VRAM | Handles |
|------|-------|------|---------|
| 1 | phi4-mini | ~2.5GB | Simple queries, direct answers, routing JSON |
| 2 | qwen2.5:7b Q4 | ~4.5GB | Standard tool calling, most interactions |
| 3a | Gemini 2.0 Flash | cloud free | Deep research, complex reasoning |
| 3b | Claude Haiku | cloud Pro $ | Vision, email, error explain, doc summarize |

## VRAM Budget
- System + apps idle : ~2GB
- phi4-mini          : ~2.5GB
- qwen2.5:7b Q4      : ~4.5GB
- Total LLM          : ~7GB / 8GB
- faster-whisper     : CPU only

## Tool Tier Config (config.json)
- SIMPLE_TOOLS → phi4-mini answers directly
- LOCAL_TOOLS  → qwen2.5:7b executes
- GEMINI_TOOLS → Gemini Flash
- CLAUDE_TOOLS → Claude Haiku
- Fallback     → cloud down = qwen2.5:7b local

## Key Design Decisions
- Routing is by tool name only — never a dynamic LLM decision
- tool_adapter.py: one unified tool schema → Ollama / Gemini / Anthropic formats
- All tools execute locally regardless of which brain called them
- Conversation memory: rolling 8-turn window passed with every request
- faster-whisper on CPU to preserve full VRAM for LLM
