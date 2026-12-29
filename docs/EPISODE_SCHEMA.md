# Episode JSON Schema & Visual Components Reference

Every episode in `channels/<slug>/queue/ep_XXX.json` is validated by Pydantic (`src/shorts_factory/schemas/episode.py`).

---

## 1. Top-Level `EpisodeSpec` Fields

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `episode_id` | `string` | Yes | Unique ID matching filename (e.g., `"ep_001"`) |
| `channel` | `string` | Yes | Channel slug matching `channels/<slug>/` |
| `format` | `"short" \| "long"` | No | Defaults to `"short"` (`1080×1920`). `"long"` renders `1920×1080`. |
| `title` | `string` (5–100 chars) | Yes | Video title |
| `description` | `string` | No | YouTube description |
| `hashtags` | `string[]` | No | Hashtags list |
| `topic_slug` | `string` | No | Kebab-case slug recorded in `history.json` to prevent duplicates |
| `source_data_note` | `string` | No | On-screen footer citation in `remotion_graph` (e.g., `"Source: NOAA & USGS"`) |
| `related_episode_id` | `string` | No | Funnel link from a derived Short to its parent Long-form episode ID |
| `pinned_comment` | `string` | No | First comment prompt exported to `REVIEW_BATCH.md` |
| `status` | `EpisodeStatus` | No | `"draft"` → `"reviewed"` → `"approved"` → `"rendered"` → `"published"` (or `"rejected"`) |
| `approved_by_human` | `bool` | No | Set to `true` only via `factory review` |
| `human_notes` | `string` | No | Editorial notes attached during review |
| `graph_scenes` | `GraphScene[]` | For `remotion_graph` | Scene list for Shorts or flat Long-form videos |
| `scenes` | `VisualScene[]` | For `remotion_cartoon` / `ffmpeg_visual` | Scene list for cartoon or image-based videos |
| `chapters` | `ChapterSpec[]` | Optional for `"long"` | Multi-chapter long-form structure rendered chapter-by-chapter (resumable & RAM-safe) |

---

## 2. `remotion_graph` — `GraphScene` & All 10 `visual_type` Components

Each item in `graph_scenes`:
```json
{
  "id": "s1",
  "narration": "Drop Mount Everest into the deepest ocean trench, and two kilometers of water remain above its peak.",
  "visual_type": "hook_counter",
  "headline": "Deepest Point on Earth",
  "subtitle": "Challenger Deep, Mariana Trench",
  "unit": "m",
  "highlight_label": "BELOW SEA LEVEL",
  "sfx_cue": "impact",
  "points": [
    {
      "label": "Challenger Deep",
      "value": 10935,
      "display_value": "10,935 m",
      "sublabel": "Mariana Trench",
      "color": "#38BDF8",
      "series": ""
    }
  ]
}
```

### Supported `visual_type` Values

| `visual_type` | Recommended Points | Visual Behavior |
| :--- | :---: | :--- |
| `hook_counter` | 1 | Giant spring-animated counter in the first 2 seconds (best for Scene 1) |
| `bar_chart` | 2–6 | Horizontal animated bars with optional `highlight_label` emphasis |
| `line_reveal` | 3–10 | Real-time animated SVG curve with gradient area and labeled inflection points |
| `dual_line_reveal` | 6–16 (2 `series`) | Two simultaneous contrasting SVG curves (set `point.series` to name each line) |
| `split_vs` | 2 | Side-by-side (16:9) or stacked (9:16) glowing comparison cards |
| `timeline_milestones` | 3–6 | Animated horizontal timeline with glowing nodes and alternating cards |
| `stat_grid` | 3–4 | 2×2 (or 3-card) KPI terminal grid revealing metrics in sequence |
| `scale_race` | 2–5 | Multi-level progress bars + logarithmic ruler across orders of magnitude |
| `progress_era_counter` | 2–6 | Continuous animated counter synced with era labels and a golden progress bar |
| `chapter_title` | 1 | Animated chapter title card for long-form section transitions |

**Available `sfx_cue` values:** `"none"`, `"click"`, `"impact"`, `"whoosh"`, `"riser"`.

---

## 3. `remotion_cartoon` & `ffmpeg_visual` — `VisualScene`

Each item in `scenes`:
```json
{
  "id": "s1",
  "narration": "How do engineers anchor concrete bridge towers inside a rushing river?",
  "badge_label": "THE PARADOX",
  "animation_preset": "bridge_paradox",
  "image_prompt": "2D cartoon river bridge with submerged concrete piers under flowing blue water",
  "camera_motion": "zoom_in",
  "sfx_cue": "impact",
  "asset_file": null
}
```

- **`camera_motion` (`ffmpeg_visual`):** `"zoom_in"`, `"zoom_out"`, `"pan_left"`, `"pan_right"`.
- **`asset_file` (`ffmpeg_visual`):** Optional explicit filename inside `channels/<slug>/assets/<episode_id>/`. If omitted, `ImageWorker` looks for `<scene_id>.png/.jpg/.webp` or calls `comfyui_flux` / `fal_flux` / `placeholder`.
- **Built-in `animation_preset` values (`remotion_cartoon`):**
  - `bridge_paradox`, `cofferdam_barge`, `interlocking_steel`, `dewatering_pit`, `bedrock_piles`, `final_bridge`.
  - To add new cartoon themes, create components in `remotion/src/components/cartoon/` and register their preset keys in `remotion/src/compositions/CartoonInfra.tsx`.

---

## 4. Long-Form Native Chapters (`format: "long"`)

For 8–10 minute (or longer) videos, use `chapters` so `factory build` renders one chapter at a time (resuming cleanly if interrupted and avoiding high RAM spikes) and concatenates them with an automatic `*.chapters.txt` timestamp file:

```json
{
  "episode_id": "ep_010",
  "channel": "example-data-viz",
  "format": "long",
  "title": "From Sea Surface to Challenger Deep: Every Layer of the Ocean",
  "status": "draft",
  "chapters": [
    {
      "id": "ch1",
      "title": "The Sunlight Zone",
      "graph_scenes": [ /* ... */ ]
    },
    {
      "id": "ch2",
      "title": "The Midnight Zone",
      "graph_scenes": [ /* ... */ ]
    }
  ]
}
```

---

## 5. `YPPCriticAgent` Scoring Rules

Running `uv run factory critique --channel <slug>` evaluates every episode on a 0–10 scale:
- **Pass threshold:** Overall score `>= 8.0`, `ypp_safety_score >= 7.5`, and zero `YPP/YMYL` compliance flags.
- **Checks performed:**
  1. Forbidden cliché phrases in the opening (`channel.yaml` `editorial.forbidden_patterns`).
  2. Opening sentence length (flags hooks longer than 18 words; recommends `< 15` words).
  3. Short-form word count and minimum scene count (`>= 4` for `remotion_graph`, `>= 6` for visual/cartoon engines).
  4. YMYL / spam compliance scan (e.g., financial advice promises, medical claims, engagement bait).
  5. Narration density on `graph_scenes` (flags scenes with `< 6` words to prevent silent/repetitive chart flags).
  6. Unique `image_prompt` verification across all `scenes`.
  7. Long-form mid-video like-and-share CTA reminder (suggestion only, never applied to Shorts).
- **Important:** Even when an episode passes with `10/10`, `critique` stops at `"status": "reviewed"` and **never** auto-approves. A human must run `factory review`.
