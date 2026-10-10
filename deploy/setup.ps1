# Jarvis Windows Setup Script
# Run from C:\Projects\Jarvis

Write-Host "=== Jarvis Setup ===" -ForegroundColor Cyan

# 1. Check Ollama
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Install Ollama from https://ollama.com and re-run this script." -ForegroundColor Yellow
    exit 1
}

# 2. Pull models
Write-Host "Pulling models..." -ForegroundColor Cyan
ollama pull phi4-mini
ollama pull qwen2.5:7b-instruct-q4_K_M

# 3. Create venv
Write-Host "Creating venv..." -ForegroundColor Cyan
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 4. Install deps
Write-Host "Installing dependencies..." -ForegroundColor Cyan
pip install --upgrade pip
pip install faster-whisper
pip install sounddevice soundfile
pip install piper-tts
pip install openwakeword
pip install anthropic
pip install google-genai
pip install ollama
pip install pyperclip

Write-Host "Done. Fill in API keys in config.json." -ForegroundColor Green
Write-Host "MANUAL STEP: Download Piper voice model files from https://huggingface.co/rhasspy/piper-voices" -ForegroundColor Yellow
Write-Host "  Get en_US-ryan-high.onnx and en_US-ryan-high.onnx.json, place in models/piper/" -ForegroundColor Yellow
Write-Host "  (piper binary is already bundled in the piper-tts pip package)" -ForegroundColor Yellow
Write-Host "Then run: python src/main.py" -ForegroundColor Green
