# Contributing to `shorts-factory`

Thank you for your interest in contributing! `shorts-factory` is built as a modular, Git-first framework for producing faceless short-form (`9:16`) and long-form (`16:9`) educational videos with human-in-the-loop quality control.

## Development Setup

```bash
git clone <repo-url> shorts-factory
cd shorts-factory
uv sync --python 3.12 --extra dev --link-mode=copy
cd remotion && npm install && cd ..
```

Run the test suite and linter before opening a pull request:

```bash
uv run pytest
uv run ruff check src tests
```

## Good Ways to Contribute

- **New Remotion visual components:** Add a component under `remotion/src/components/`, register its `visual_type` in `src/shorts_factory/schemas/episode.py` and `remotion/src/types.ts`, and wire it in `remotion/src/compositions/GraphShort.tsx`.
- **New 2D cartoon presets:** Add animated SVG scenes under `remotion/src/components/cartoon/` and wire them in `remotion/src/compositions/CartoonInfra.tsx`.
- **New TTS / LLM / Image providers:** Follow the existing worker interfaces in `src/shorts_factory/workers/` and `src/shorts_factory/agents/llm_client.py`.
- **Hardware profiles & cross-platform fixes:** Improve Linux/macOS/Windows portability for FFmpeg, Chromium/Remotion, and PyTorch/CUDA setups.
- **Documentation & starter templates:** Keep `README.md`, `docs/`, and the `channels/example-*` templates clear and tested.

## Pull Request Guidelines

1. Never commit private channel configs, personal scripts, API keys, `.env` files, or rendered `.mp4`/`.wav` binaries.
2. Add or update unit tests in `tests/test_pipeline.py` for any schema, critic, or rendering pipeline change.
3. Keep PRs focused and describe how you tested them (including OS and profile used).
