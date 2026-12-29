# AI Agent Guidelines Template (`AGENTS.example.md`)

> Copy this file to `AGENTS.md` (which is gitignored by default) to configure persistent rules for your AI coding assistant (Antigravity, Claude Code, Cursor, etc.) without committing your private channel strategy to Git.

## Core Principles
1. **Original, educational content only:** Every video must combine original narration with code-rendered charts, procedural animation, or original visuals—never silent slideshows or unattributed scraped clips.
2. **Mandatory Human-in-the-Loop Gate:** No agent may render final videos without explicit human approval.
   - Always read `channels/<slug>/STYLE_BIBLE.md`, `channels/<slug>/channel.yaml`, and `channels/<slug>/history.json` before drafting new scripts (never repeat covered topics).
   - Save new episodes with `"status": "draft"` in `channels/<slug>/queue/ep_XXX.json`.
   - Run `uv run factory critique --channel <slug>` so `YPPCriticAgent` scores each draft (`>= 8.0/10`), updates status to `reviewed` *(never auto-approved)*, and exports `channels/<slug>/REVIEW_BATCH.md`.
   - Present `REVIEW_BATCH.md` to the human editor for approval (`uv run factory review --channel <slug>`).
   - Only run `uv run factory build` on episodes with `"status": "approved"`.
3. **Long-form vs. Short-form discipline:**
   - **Shorts (`format: "short"`):** Crisp 0–2s hook (< 15 words), no cliché greetings, no like/subscribe CTAs.
   - **Long-form (`format: "long"`):** Focused 8–10 min chapters (or multi-chapter documentaries), with at most one natural mid-video like/subscribe/share pause during a scene transition.

## Your Channels (Customize Locally)

| Channel (`slug`) | Engine | Visual Style | Voice & Pacing | Style Bible |
| :--- | :--- | :--- | :--- | :--- |
| `my-data-channel` | `remotion_graph` | Dark editorial data viz (`#090D16` + grid) | `chatterbox` (or `kokoro_onnx`) | `channels/my-data-channel/STYLE_BIBLE.md` |
| `my-explainer-channel` | `remotion_cartoon` | 2D vector animation + iris wipe | `chatterbox` (or `kokoro_onnx`) | `channels/my-explainer-channel/STYLE_BIBLE.md` |
