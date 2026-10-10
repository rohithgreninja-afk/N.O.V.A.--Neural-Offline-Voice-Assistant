# 05 — Pi 5 Migration Spec (Phase 6 — DEFERRED)

## Goal
Move wake word detection + audio I/O to Pi 5 as always-on hub.
Laptop becomes compute node only. Pi bridges audio to laptop via MQTT/Wyoming.

## Pi 5 Software Stack
- OpenWakeWord           — wake word detection (CPU)
- Wyoming satellite      — audio bridge protocol
- Mosquitto              — MQTT message broker
- Home Assistant         — smart device hub (future)

## Architecture Change
Pi 5 (always on):
  mic → OpenWakeWord → Wyoming → MQTT publish "wake_detected"

Laptop (when on):
  MQTT subscribe → stt.py → brain.py → tts.py → speaker on Pi

## Fallback (laptop off)
  Pi → cloud STT (Whisper API) → Groq llama-3.3-70b → Pi TTS

## Migration Checklist (fill in at Phase 6)
- [ ] Install Raspberry Pi OS Lite on Pi 5
- [ ] Install Mosquitto + configure broker
- [ ] Install OpenWakeWord on Pi
- [ ] Install Wyoming satellite on Pi
- [ ] Add MQTT client to listener.py
- [ ] Add MQTT subscriber to main.py
- [ ] Test end-to-end Pi → laptop → Pi audio round trip
- [ ] Set up static IP or hostname for Pi on local network

## Notes
- Pi 5 has enough CPU for OpenWakeWord (~3% load)
- Do NOT run STT or LLM on Pi 5 — offload to laptop
- USB mic + USB speaker on Pi for always-on audio
