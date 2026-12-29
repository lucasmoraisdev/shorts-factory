# Style Bible Template — `example-visual-story`

Template style bible for an **`ffmpeg_visual`** channel (image frames + Ken Burns camera motion + kinetic `.ASS` captions + SFX + ambient audio mix).

## 1. Image Sourcing Options
Configure `images.provider` in your hardware profile (`profiles/*.yaml`):
- `folder_manual`: Place your own PNG/JPG frames in `channels/<slug>/assets/<episode_id>/s1.png`, `s2.png`, etc. (falls back cleanly to styled placeholder cards if an image is not yet present).
- `comfyui_flux`: Automatically generates Flux.1 images locally ($0) via ComfyUI on `http://127.0.0.1:8188`.
- `fal_flux`: Generates Flux.1 Schnell images via fal.ai API (`FAL_KEY` in `.env`).
- `placeholder`: Renders clean typographic/gradient cards for rapid script & timing tests.

## 2. Script & Pacing Rules
- **Short length:** 6–10 visual scenes (~1 scene every 4–5 seconds), ~95–135 words.
- **Unique prompts:** Every scene must have a distinct `image_prompt` and `badge_label`.
