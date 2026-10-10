# 02 — Voice Module Spec

## Files
- stt.py — speech to text via faster-whisper
- tts.py — text to speech via Piper

## STT Contract (stt.py)
- Model: faster-whisper medium
- Device: CPU (preserves VRAM for LLM)
- Input: raw audio bytes or file path
- Output: transcript string
- Language: auto-detect (en primary)
- Expected latency: 1-2s on i9-14900HX for a 5s utterance

## TTS Contract (tts.py)
- Engine: Piper TTS
- Model: en_US-ryan-high
- Device: CPU
- Input: response text string
- Output: plays audio directly to default output device
- Expected latency: <200ms to first audio chunk

## Audio I/O
- Library: sounddevice + soundfile
- Mic device: system default (configurable in config.json as mic_device)
- Recording: VAD-gated or fixed-duration capture (decide in Phase 2)

## Notes
- PyAudio on Windows requires prebuilt wheel — use pipwin or .whl from Gohlke
- faster-whisper install: pip install faster-whisper
- Piper: download binary + voice model separately from piper releases
