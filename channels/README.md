# Channels Directory (`channels/`)

Each channel lives in its own folder under `channels/<slug>/` with the following layout:

```text
channels/<slug>/
├── channel.yaml      # Required: engine, voice, visual palette, editorial targets, publishing slots
├── STYLE_BIBLE.md    # Recommended: editorial tone, visual rules, and guidelines for humans & AI agents
├── history.json      # Optional: list of covered topic slugs so agents never repeat topics
├── queue/            # Episode specs (ep_001.json, ep_002.json, ...)
│   └── ep_001.json
└── assets/           # Optional (ffmpeg_visual engine): custom scene images per episode (assets/ep_001/s1.png)
```

## Included Starter Templates

This repository ships with three clean starter templates—one for each rendering engine:

| Template Slug | Engine | Best For |
| :--- | :--- | :--- |
| `example-data-viz` | `remotion_graph` | Animated data charts, counters, scale races, and timelines (100% vector React/Remotion) |
| `example-cartoon-explainer` | `remotion_cartoon` | Animated 2D vector cartoon explainer scenes with iris-wipe transitions |
| `example-visual-story` | `ffmpeg_visual` | Ken Burns motion over local images, ComfyUI Flux, or fal.ai Flux frames + kinetic `.ASS` captions |

## Creating Your Own Private Channel

Copy any starter template folder to a new slug (e.g., `channels/my-channel/`).
By default, `.gitignore` ignores all custom folders inside `channels/` except the starter templates—so your own channel configs, scripts, and queues remain private on your machine unless you explicitly choose to track them.

See [docs/CREATE_A_CHANNEL.md](../docs/CREATE_A_CHANNEL.md) for the full step-by-step guide.
