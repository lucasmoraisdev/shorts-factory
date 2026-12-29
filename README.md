# shorts-factory

**Git-first, multi-agent factory for faceless YouTube Shorts (`9:16`) and Long-Form (`16:9`) educational videos — runnable 100% locally at \$0 operating cost.**

`shorts-factory` turns structured JSON episode specs into fully narrated, word-aligned, captioned, sound-mixed MP4 videos using **Remotion** (React/SVG animated charts & 2D cartoons) or **FFmpeg** (Ken Burns visual storytelling), guarded by an automated **YPP quality critic** and a **mandatory Human-in-the-Loop approval gate**.

---

## Highlights

- **3 Modular Rendering Engines:**
  - `remotion_graph` — 100% code-rendered animated data visualizations (10 chart/scene components: `hook_counter`, `bar_chart`, `line_reveal`, `dual_line_reveal`, `split_vs`, `timeline_milestones`, `stat_grid`, `scale_race`, `progress_era_counter`, `chapter_title`).
  - `remotion_cartoon` — Procedural 2D vector cartoon animations with circular iris-wipe transitions at 30 fps.
  - `ffmpeg_visual` — High-speed Ken Burns motion over local images, local ComfyUI Flux, or fal.ai Flux frames with kinetic `.ASS` captions.
- **Zero-Cost Local Audio & Subtitles:**
  - **TTS:** Chatterbox TTS (GPU, optional voice reference), Kokoro ONNX (fast CPU), Edge-TTS, or ElevenLabs.
  - **Word-level alignment:** `faster-whisper` with automatic decimal/percentage/hyphen token merging and sentence-aware caption chunking.
  - **Studio audio mix:** Automatic procedural royalty-free SFX (`impact`, `whoosh`, `click`, `riser`), ambient music beds, EQ, and `-14 LUFS` loudness normalization.
- **Multi-Agent + Human-in-the-Loop Pipeline:**
  - Agents 1–4 (`Strategist` → `Scriptwriter` → `YPPCritic` → `ArtDirector`) draft, audit, and enrich scripts into a readable `REVIEW_BATCH.md` dossier.
  - `factory build` **only renders episodes explicitly approved by a human** (`status: "approved"`).
- **Portable Hardware Profiles:** Run on a CPU-only laptop (`cpu-only`), a 4 GB VRAM GPU laptop (`laptop-4gb`), a 12 GB+ workstation (`workstation-gpu`), or a hybrid cloud setup (`cloud-lite`).
- **Private Channels Stay Local:** `.gitignore` automatically ignores custom channels in `channels/*`, `AGENTS.md`, credentials, models, and rendered videos—so you can fork/clone safely without leaking your private content.

---

## Pipeline Overview

```text
  [1] Draft JSON (manual, AI chat, or `factory plan`)
           │
           ▼
  [2] `factory critique`  ──► YPPCriticAgent + ArtDirectorAgent ──► REVIEW_BATCH.md
           │                   (status: draft → reviewed; never auto-approved)
           ▼
  [3] `factory review`    ──► Human-in-the-Loop Approval Gate
           │                   (status: reviewed → approved | rejected)
           ▼
  [4] `factory build`     ──► TTS ──► Faster-Whisper ──► SFX/Music Mix ──► Remotion / FFmpeg MP4
           │
           ▼
  [5] `factory compile-weekly` (optional 16:9 compilation) & `factory publish` (YouTube API v3)
```

---

## Quickstart (5 Minutes to Your First MP4)

### Prerequisites
- **Git**
- **Python 3.11–3.13** + [**uv**](https://docs.astral.sh/uv/)
- **Node.js 20+** (for Remotion engines)
- **FFmpeg** (available on `PATH`)

> Need platform-specific install commands (Windows / Linux / macOS) or GPU setup? See [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md).

### 1. Clone & Install

```bash
git clone <url-of-this-repo> shorts-factory
cd shorts-factory

# Python environment (core + dev tools)
uv sync --python 3.12 --extra dev --link-mode=copy

# Remotion engine dependencies
cd remotion && npm install && cd ..
```

*(Optional: add `--extra youtube` to `uv sync` if you want automated YouTube Data API v3 scheduling.)*

### 2. Run the Starter Template End-to-End

The repository includes 3 ready-to-use starter templates (`example-data-viz`, `example-cartoon-explainer`, `example-visual-story`).

```bash
# 1. Inspect configured channels and queues
uv run factory status

# 2. Audit the demo script offline ($0) and generate REVIEW_BATCH.md
uv run factory critique --channel example-data-viz

# 3. Approve the reviewed episode (interactive mode, or pass --approve ep_001)
uv run factory review --channel example-data-viz --approve ep_001

# 4. Render the final MP4!
#    Use --profile cpu-only (no GPU needed) or --profile laptop-4gb (NVIDIA GPU + Chatterbox)
uv run factory build --channel example-data-viz --episode ep_001 --profile cpu-only
```

Your rendered MP4 will be written to `output/example-data-viz/ep_001_short.mp4`.

---

## Hardware Profiles (`profiles/`)

| Profile | GPU Needed? | LLM (`plan`) | TTS | Subtitles | Images (`ffmpeg_visual`) | Video Codec |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| `cpu-only` | No | `manual_batch` | `kokoro_onnx` (CPU) | `faster_whisper` (`small.en` int8) | `folder_manual` | `libx264` |
| `laptop-4gb` | 4 GB NVIDIA | `manual_batch` | `chatterbox` (2-pass low-VRAM CUDA) | `faster_whisper` (`small.en` CPU int8) | `folder_manual` | `h264_nvenc` (auto fallback `libx264`) |
| `workstation-gpu` | 12 GB+ NVIDIA | `ollama` (`qwen2.5:14b`) | `chatterbox` (CUDA) | `faster_whisper` (`medium.en` fp16) | `comfyui_flux` | `h264_nvenc` |
| `cloud-lite` | Optional | `gemini` (`gemini-2.5-flash`) | `chatterbox` (auto) | `faster_whisper` (`small.en` int8) | `fal_flux` | `h264_nvenc` |

> **First run with `chatterbox`:** On the first build using a Chatterbox profile, `TTSWorker` automatically creates an isolated Python 3.11 runtime under your user cache directory (`%LOCALAPPDATA%/shorts-factory/chatterbox-venv` on Windows or `~/.cache/shorts-factory/chatterbox-venv` on Linux/macOS) and installs PyTorch CUDA if `nvidia-smi` is detected. You can override this via `CHATTERBOX_PYTHON`.

---

## CLI Reference

```bash
# Show channels, queue counts, approval states, and rendered MP4 count
uv run factory status

# Generate new episode drafts with Agents 1–4 (requires ollama, gemini, or openai profile)
uv run factory plan --channel <slug> --count 4 --profile workstation-gpu --format short

# Run YPP Critic + Art Director offline ($0) and regenerate REVIEW_BATCH.md
uv run factory critique --channel <slug> [--episode ep_001]

# Human-in-the-Loop review gate (interactive prompt or batch flags)
uv run factory review --channel <slug>
uv run factory review --channel <slug> --approve ep_001,ep_002
uv run factory review --channel <slug> --reject ep_003 --note "Needs stronger hook"
uv run factory review --channel <slug> --approve-all

# Render approved episodes (pass --force only for quick local tests)
uv run factory build --channel <slug> --episode ep_001 --profile cpu-only
uv run factory build --all --profile laptop-4gb

# Compile rendered Shorts into a 16:9 widescreen video with YouTube chapters
uv run factory compile-weekly --channel <slug> --profile cpu-only --name weekly_01

# Preview (--dry-run) or execute (--live) scheduled uploads via YouTube Data API v3
uv run factory publish --channel <slug> --dry-run
uv run factory publish --channel <slug> --live
```

---

## Documentation Guides

| Guide | What You Will Learn |
| :--- | :--- |
| [**Getting Started & Troubleshooting**](docs/GETTING_STARTED.md) | Windows/Linux/macOS setup, FFmpeg, Chatterbox vs Kokoro vs Edge-TTS, Chromium/Remotion flags, `.env` keys |
| [**Creating Your Own Channel**](docs/CREATE_A_CHANNEL.md) | Folder structure, `channel.yaml`, `STYLE_BIBLE.md`, custom voice references, and AI-agent workflow (`AGENTS.example.md`) |
| [**Episode JSON & Visual Components**](docs/EPISODE_SCHEMA.md) | Full schema for Shorts & Long-Form (`chapters`), all 10 `remotion_graph` chart types, `remotion_cartoon` presets, and `YPPCriticAgent` rules |
| [**YouTube Auto-Publishing**](docs/YOUTUBE_PUBLISHING.md) | Google Cloud Console OAuth setup, daily quota limits, and scheduled publishing |
| [**Contributing**](CONTRIBUTING.md) | Dev setup, running tests/ruff, and adding new chart or cartoon components |

---

## Project Layout

```text
shorts-factory/
├── assets/
│   ├── voices/            # Optional user-supplied WAV voice references (gitignored)
│   └── workflows/         # ComfyUI Flux workflow JSON
├── channels/
│   ├── example-data-viz/          # Starter template (remotion_graph)
│   ├── example-cartoon-explainer/ # Starter template (remotion_cartoon)
│   └── example-visual-story/      # Starter template (ffmpeg_visual)
├── docs/                  # Community guides
├── profiles/              # Hardware & provider profiles (cpu-only, laptop-4gb, workstation-gpu, cloud-lite)
├── remotion/              # React/TypeScript Remotion compositions (GraphShort & CartoonInfra)
├── src/shorts_factory/
│   ├── agents/            # Strategist, Scriptwriter, YPPCritic, ArtDirector, LLM client, review sheet
│   ├── publisher/         # YouTube Data API v3 uploader & slot scheduler
│   ├── schemas/           # Pydantic models (EpisodeSpec, GraphScene, VisualScene, ChapterSpec)
│   ├── workers/           # TTS, Faster-Whisper subtitles, ImageWorker, Remotion/FFmpeg renderers
│   ├── cli.py             # Typer CLI entrypoint (`factory`)
│   └── config.py          # Channel & profile config loaders
├── tests/                 # Pytest suite
├── AGENTS.example.md      # Copy to AGENTS.md to configure local AI coding agent rules
└── .env.example           # Optional API keys (only for cloud profiles)
```

---

## Running Tests

```bash
uv run pytest
```

## License

Released under the [MIT License](LICENSE).
