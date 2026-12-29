# Getting Started & Troubleshooting

This guide covers full installation on **Windows, Linux, and macOS**, TTS/GPU setup, environment variables, and common fixes.

---

## 1. Install Prerequisites

### Windows
```powershell
# FFmpeg
winget install --id Gyan.FFmpeg -e

# uv (Python package & runtime manager)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Node.js 20+ (LTS)
winget install --id OpenJS.NodeJS.LTS -e
```

### macOS (Homebrew)
```bash
brew install ffmpeg uv node@20 git
```

### Ubuntu / Debian Linux
```bash
sudo apt update && sudo apt install -y ffmpeg git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
# Install Node.js 20+ via nvm or NodeSource
```

Verify all tools are on `PATH`:
```bash
ffmpeg -version
uv --version
node -v
```

---

## 2. Install Project Dependencies

```bash
git clone <url-of-this-repo> shorts-factory
cd shorts-factory

# Core + dev dependencies (Python 3.12 isolated .venv)
uv sync --python 3.12 --extra dev --link-mode=copy

# Optional: include YouTube Data API v3 upload dependencies
uv sync --python 3.12 --extra dev --extra youtube --link-mode=copy

# Remotion (React/TypeScript video renderer)
cd remotion && npm install && cd ..
```

Run the test suite to confirm your environment works:
```bash
uv run pytest
```

---

## 3. Choosing a Hardware Profile & TTS Engine

Pick the profile that matches your machine in `profiles/`:

### Option A: No NVIDIA GPU (`--profile cpu-only`)
- **TTS:** `kokoro_onnx` (downloads `kokoro-v1.0.onnx` + `voices-v1.0.bin` automatically into `models/kokoro/` on first run; fast on CPU, \$0).
- **Subtitles:** `faster_whisper` (`small.en`, CPU `int8`).
- **Encoding:** `libx264`.
- **Fallback:** If Kokoro fails for any reason, `TTSWorker` automatically falls back to `edge_tts` (free online Microsoft Neural voices).

### Option B: Laptop with 4–6 GB NVIDIA GPU (`--profile laptop-4gb`)
- **TTS:** `chatterbox` (expressive documentary-grade voice, \$0 local GPU).
  - On GPUs with `<= 6.5 GB` VRAM (e.g., RTX 3050 Laptop 4 GB), `chatterbox_runner.py` automatically switches to a **2-pass CUDA offload pipeline** (T3 tokens on GPU → offload → S3Gen audio synthesis on GPU), keeping peak VRAM around ~2.1 GB without RAM thrashing.
- **First-run auto-bootstrap:** `TTSWorker` automatically creates an isolated Python 3.11 venv in your cache directory (`%LOCALAPPDATA%/shorts-factory/chatterbox-venv` on Windows, `~/.cache/shorts-factory/chatterbox-venv` on Linux/macOS) and installs `chatterbox-tts` + PyTorch CUDA 12.4.
- **Encoding:** `h264_nvenc` (auto-falls back to `libx264` if NVENC is unavailable).

### Option C: Workstation 12 GB+ NVIDIA GPU (`--profile workstation-gpu`)
- **LLM:** Local **Ollama** (`ollama pull qwen2.5:14b`) on `http://127.0.0.1:11434` for automated `factory plan`.
- **Images (`ffmpeg_visual`):** Local **ComfyUI** on `http://127.0.0.1:8188` using `assets/workflows/flux_schnell_9x16.json` (`flux1-schnell-fp8.safetensors`, `ae.safetensors`, `t5xxl_fp8_e4m3fn.safetensors`, `clip_l.safetensors`).
- **TTS / Subtitles / Render:** Chatterbox CUDA + Faster-Whisper `medium.en` (`float16`) + `h264_nvenc`.

### Option D: Hybrid Cloud (`--profile cloud-lite`)
- Uses **Gemini Flash** (`GEMINI_API_KEY`) for automated planning and **fal.ai Flux Schnell** (`FAL_KEY`) for `ffmpeg_visual` images while keeping TTS, subtitles, and rendering local (\$0).

---

## 4. Environment Variables (`.env`)

Copy `.env.example` to `.env` only if you need cloud APIs or custom overrides:

| Variable | Required? | Purpose |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | Optional | Enables `llm.provider: gemini` in `factory plan` |
| `OPENAI_API_KEY` | Optional | Enables `llm.provider: openai` in `factory plan` |
| `FAL_KEY` | Optional | Enables `images.provider: fal_flux` |
| `ELEVENLABS_API_KEY` | Optional | Enables `tts.provider: elevenlabs` |
| `ELEVENLABS_VOICE_ID` | Optional | ElevenLabs voice ID |
| `CHATTERBOX_PYTHON` | Optional | Override path to an existing Python 3.11 executable with `chatterbox-tts` installed |
| `REMOTION_BROWSER_EXECUTABLE` | Optional | Override path to Chrome/Edge/Chromium for Remotion rendering |

---

## 5. Audio Assets (`assets/music/` & `assets/sfx/`)

You do **not** need to download sound effects or background music manually. On the first render, `ensure_default_audio_assets()` automatically synthesizes clean, royalty-free procedural WAV files into `assets/sfx/` (`whoosh`, `impact`, `click`, `riser`) and `assets/music/` (`ambient_tech`, `ambient_data`). You can replace any of those files locally with your own royalty-free WAV tracks.

---

## 6. Troubleshooting

- **`factory build` skips my episode (`status=draft` or `status=reviewed`):**
  This is the Human-in-the-Loop Gate working as intended. Run:
  ```bash
  uv run factory critique --channel <slug>
  uv run factory review --channel <slug> --approve <episode_id>
  ```
- **Remotion fails to launch browser on Windows / OneDrive paths:**
  `render_remotion.py` auto-detects system Chrome/Edge/Chromium. If your browser is in a non-standard path, set `REMOTION_BROWSER_EXECUTABLE` in `.env`.
- **`ffmpeg` not found after `winget install`:**
  Open a new terminal window so Windows refreshes `PATH` (note: `media_utils.py` also searches WinGet package folders automatically).
- **Accented characters in Windows folder path break `espeak-ng` (Kokoro TTS):**
  Already handled automatically! `TTSWorker` mirrors the `espeak-ng` DLL and data into an ASCII-safe directory under `%LOCALAPPDATA%/shorts-factory/espeak-ng`.
- **Previewing Remotion scenes interactively in a browser:**
  ```bash
  cd remotion
  npm run studio
  ```
