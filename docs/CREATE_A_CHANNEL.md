# Creating Your Own Channel

`shorts-factory` is designed so every channel is a self-contained folder under `channels/<your-slug>/`.
By default, `.gitignore` ignores custom folders in `channels/*` (only tracking the `example-*` starter templates), keeping your channel ideas, scripts, and branding completely private.

---

## Step 1: Copy a Starter Template

Choose the template matching the rendering engine you want:

| Engine | Template to Copy | Best For |
| :--- | :--- | :--- |
| `remotion_graph` | `channels/example-data-viz/` | Animated data charts, timelines, rankings, and scale comparisons |
| `remotion_cartoon` | `channels/example-cartoon-explainer/` | Procedural 2D vector cartoon animations |
| `ffmpeg_visual` | `channels/example-visual-story/` | Illustrated cutaways, photo/AI-image storytelling + Ken Burns motion |

Example:
```bash
cp -r channels/example-data-viz channels/space-by-numbers
```

---

## Step 2: Configure `channel.yaml`

Open `channels/space-by-numbers/channel.yaml` and update your channel metadata:

```yaml
slug: space-by-numbers              # Must match the folder name
display_name: "Space By Numbers"    # Rendered in the top-left brand pill
language: en-US                     # Used by Faster-Whisper and TTS
niche: "Astronomy and spaceflight scale explained with animated data charts"
engine: remotion_graph              # remotion_graph | remotion_cartoon | ffmpeg_visual

voice:
  chatterbox_ref_audio: ""          # Optional: "assets/voices/my_voice.wav"
  chatterbox_exaggeration: 0.42     # 0.35–0.50 keeps documentary pacing natural
  chatterbox_cfg_weight: 0.50
  kokoro_voice: am_onyx             # Used when profile tts.provider == kokoro_onnx
  edge_voice: en-US-BrianMultilingualNeural
  speed: 0.96
  bass_boost_db: 1.8
  treble_boost_db: 1.0
  music_bed: ambient_data           # ambient_data | ambient_tech

visual:
  animation_style: "dark_editorial_data_viz"
  transition_style: "cut"           # cut | iris_wipe (cartoon)
  font_family: "'Bahnschrift', 'Segoe UI', 'Arial', system-ui, sans-serif"
  style_guide: "Dark editorial space telemetry on deep navy with cyan and amber accents."
  accent_color: "#38BDF8"
  secondary_color: "#F59E0B"
  danger_color: "#EF4444"
  bg_color: "#090D16"
  caption_highlight: "#FACC15"
  burn_tech_badge: false            # true for ffmpeg_visual technical pill overlay

editorial:
  short_target_words: [85, 115]     # Enforced by YPPCriticAgent
  long_chapter_words: [220, 320]
  forbidden_patterns:
    - "hello everyone"
    - "welcome back"
    - "did you know"
    - "smash that like"
  contains_synthetic_media: false

publishing:
  daily_slots_utc: ["16:30", "23:30"]
  default_hashtags: ["#Shorts", "#Space", "#DataViz"]
  category_id: "28"                 # 27 = Education, 28 = Science & Technology
  made_for_kids: false
```

---

## Step 3: Customize `STYLE_BIBLE.md` & `history.json`

1. **`STYLE_BIBLE.md`:** Document your channel's voice tone, color discipline (e.g., max 2 highlight colors per episode), hook rules, and prohibited topics. Both you and any AI agent drafting scripts will read this file first.
2. **`history.json`:** Reset `covered_topics` to `[]`:
   ```json
   {
     "channel": "space-by-numbers",
     "covered_topics": []
   }
   ```
   `StrategistAgent` reads `history.json` so automated batches never repeat a topic slug.

---

## Step 4: (Optional) Add a Custom Voice Reference for Chatterbox

If you use `tts.provider: chatterbox` (GPU profiles):
1. Record or license a clean 10–20 second mono `.wav` voice clip (no background music or reverb).
2. Save it to `assets/voices/my_narrator.wav` (ignored by Git automatically).
3. Point `voice.chatterbox_ref_audio: "assets/voices/my_narrator.wav"` in `channel.yaml`.

---

## Step 5: Draft, Critique, Review, and Build

You can create episodes in three ways:
1. **Manual / AI Chat (`$0`):** Save episode JSON files into `channels/<slug>/queue/ep_001.json` with `"status": "draft"` (see [docs/EPISODE_SCHEMA.md](EPISODE_SCHEMA.md)).
2. **Local Ollama (`$0`):** Run `uv run factory plan --channel <slug> --count 4 --profile workstation-gpu`.
3. **Cloud LLM (Gemini/OpenAI):** Set `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` and run `uv run factory plan --channel <slug> --count 4 --profile cloud-lite`.

Then run the mandatory quality & approval pipeline:

```bash
uv run factory critique --channel space-by-numbers
uv run factory review --channel space-by-numbers
uv run factory build --channel space-by-numbers --profile cpu-only
```

---

## Step 6: (Optional) Configure Local AI Agent Rules

If you work with an AI coding assistant (Antigravity, Claude Code, Cursor, etc.):
```bash
cp AGENTS.example.md AGENTS.md
```
Edit `AGENTS.md` with your private channels, posting cadence, and editorial rules. Because `AGENTS.md` is in `.gitignore`, your private strategy will never be committed to Git.
