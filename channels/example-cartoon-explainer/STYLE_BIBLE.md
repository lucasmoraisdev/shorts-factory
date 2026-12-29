# Style Bible Template — `example-cartoon-explainer`

Template style bible for a **`remotion_cartoon`** channel (2D vector animation rendered via Remotion's `CartoonInfra` composition).

## 1. Visual Language
- **Continuous motion:** Every scene runs procedural SVG animation at 30 fps (no static slides).
- **Line & shading:** Bold `#141824` outlines (`4–6px`), cel-shaded palette, and circular iris-wipe scene transitions.
- **Built-in scene presets (`animation_preset`):**
  - `bridge_paradox`, `cofferdam_barge`, `interlocking_steel`, `dewatering_pit`, `bedrock_piles`, `final_bridge`
  - Add your own custom React/SVG presets under `remotion/src/components/cartoon/` and wire them in `CartoonInfra.tsx`.

## 2. Script & Pacing Rules
- **Opening hook (0–2s):** Open immediately with an engineering paradox (under 15 words).
- **Short length:** 6–8 scenes, ~95–135 words (~38–52 seconds).
- **Every scene needs a unique `image_prompt`** (also used as visual storyboard notes and fallback prompts if you switch engines).
