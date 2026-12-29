# Voice Reference Samples (`assets/voices/`)

When using the **`chatterbox`** TTS provider, you can optionally provide a clean 10–20 second `.wav` voice reference (mono, 24 kHz or 44.1 kHz, zero background music) so Chatterbox matches that speaking timbre.

1. Place your own licensed or self-recorded WAV file in this folder, for example:
   `assets/voices/my_narrator_ref.wav`
2. Reference it inside your channel's `channel.yaml`:
   ```yaml
   voice:
     chatterbox_ref_audio: "assets/voices/my_narrator_ref.wav"
     chatterbox_exaggeration: 0.42
     chatterbox_cfg_weight: 0.50
   ```
3. If `chatterbox_ref_audio` is left empty (`""`) or the file does not exist, Chatterbox automatically falls back to its built-in default narrator voice.

> **Note:** `*.wav` files are gitignored by default so private voice samples and generated audio are never accidentally committed to public repositories.
