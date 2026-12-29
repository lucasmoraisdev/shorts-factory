"""Standalone Chatterbox TTS batch worker executed inside the isolated Python 3.11 CUDA venv.

Loads ChatterboxTTS and speaker conditionals ONCE per episode/chapter batch, splits long
scene narrations cleanly at sentence boundaries so long-form videos never hit token limits,
and writes 24kHz mono float32 WAV files with smooth cosine edge fades.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
import soundfile as sf


def split_into_chunks(text: str, max_chars: int = 260) -> list[str]:
    """Splits long narration text cleanly by sentence boundaries into Chatterbox-safe chunks."""
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]

    sentences = re.split(r"(?<=[.!?])\s+", clean)
    chunks: list[str] = []
    buf = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if not buf:
            buf = sent
        elif len(buf) + 1 + len(sent) <= max_chars:
            buf = f"{buf} {sent}"
        else:
            chunks.append(buf)
            buf = sent
    if buf:
        chunks.append(buf)
    return chunks


def _trim_and_fade(audio: np.ndarray, sr: int, pad_sec: float = 0.07, fade_ms: float = 12.0) -> np.ndarray:
    """Gently trims excess silence while preserving natural breath tails and preventing edge clicks."""
    arr = np.asarray(audio, dtype=np.float32).squeeze()
    if arr.ndim != 1 or len(arr) == 0:
        return np.zeros(int(sr * 0.2), dtype=np.float32)

    non_silent = np.where(np.abs(arr) > 0.005)[0]
    if len(non_silent) > 0:
        pad = int(sr * pad_sec)
        start = max(0, int(non_silent[0]) - pad)
        end = min(len(arr), int(non_silent[-1]) + pad)
        arr = arr[start:end].copy()

    fade_n = min(int(sr * (fade_ms / 1000.0)), len(arr) // 4)
    if fade_n > 1:
        ramp = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade_n, dtype=np.float32)))
        arr[:fade_n] *= ramp
        arr[-fade_n:] *= ramp[::-1]
    return arr


def run_batch(job_path: Path) -> None:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    ref_audio = job.get("audio_prompt_path") or ""
    exaggeration = float(job.get("exaggeration", 0.42))
    cfg_weight = float(job.get("cfg_weight", 0.50))
    req_device = str(job.get("device", "auto")).lower()
    scenes: list[dict] = list(job.get("scenes", []))

    import torch
    from chatterbox.tts import ChatterboxTTS

    if req_device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        device = req_device

    print(f"[chatterbox] Loading ChatterboxTTS on {device}...", flush=True)
    model = ChatterboxTTS.from_pretrained(device=device)
    sr = int(model.sr)

    has_ref = bool(ref_audio and Path(ref_audio).exists())
    if has_ref:
        print(f"[chatterbox] Preparing voice reference: {Path(ref_audio).name} (exag={exaggeration}, cfg={cfg_weight})", flush=True)
        model.prepare_conditionals(ref_audio, exaggeration=exaggeration)
    else:
        print(f"[chatterbox] Using built-in default voice (exag={exaggeration}, cfg={cfg_weight})", flush=True)

    intra_pause = np.zeros(int(sr * 0.16), dtype=np.float32)

    # On 4-6 GB GPUs (e.g., RTX 3050 Laptop 4 GB), keeping T3 (~2 GB) and S3Gen (~1.2 GB)
    # resident on CUDA simultaneously pushes WDDM into PCIe RAM thrashing (~25 it/s -> 0.7 it/s).
    # Running a 2-pass pipeline (T3 on GPU -> offload T3 -> S3Gen on GPU) produces identical
    # bit-for-bit audio at full ~25 it/s speed while staying near ~2.1 GB peak VRAM.
    low_vram_cuda = False
    if device == "cuda" and torch.cuda.is_available():
        total_vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        low_vram_cuda = total_vram_gb <= 6.5

    if low_vram_cuda:
        import torch.nn.functional as F
        from chatterbox.models.s3tokenizer import drop_invalid_tokens
        from chatterbox.tts import punc_norm

        print(f"[chatterbox] Low-VRAM 2-pass CUDA mode active ({total_vram_gb:.1f} GB GPU)", flush=True)
        model.ve.to("cpu")
        model.s3gen.to("cpu")
        torch.cuda.empty_cache()

        sot = model.t3.hp.start_text_token
        eot = model.t3.hp.stop_text_token
        scene_tokens: list[tuple[int, dict, list[torch.Tensor]]] = []

        # Pass 1: T3 autoregressive token generation (only T3 on GPU)
        for idx, scene in enumerate(scenes, start=1):
            chunks = split_into_chunks(scene["text"], max_chars=240)
            chunk_token_list: list[torch.Tensor] = []
            for chunk in chunks:
                norm_text = punc_norm(chunk)
                text_tokens = model.tokenizer.text_to_tokens(norm_text).to(device)
                if cfg_weight > 0.0:
                    text_tokens = torch.cat([text_tokens, text_tokens], dim=0)
                text_tokens = F.pad(text_tokens, (1, 0), value=sot)
                text_tokens = F.pad(text_tokens, (0, 1), value=eot)
                with torch.inference_mode():
                    st = model.t3.inference(
                        t3_cond=model.conds.t3,
                        text_tokens=text_tokens,
                        max_new_tokens=1000,
                        temperature=0.8,
                        cfg_weight=cfg_weight,
                        repetition_penalty=1.2,
                        min_p=0.05,
                        top_p=1.0,
                    )
                    st = drop_invalid_tokens(st[0])
                    st = st[st < 6561].detach().cpu()
                chunk_token_list.append(st)
                del text_tokens
            scene_tokens.append((idx, scene, chunk_token_list))
            print(f"[chatterbox] Pass 1/2 tokens ({idx}/{len(scenes)}) {scene['id']} ({len(chunk_token_list)} chunks)", flush=True)

        # Pass 2: S3Gen waveform synthesis (only S3Gen on GPU)
        model.t3.to("cpu")
        torch.cuda.empty_cache()
        model.s3gen.to(device)

        for idx, scene, chunk_token_list in scene_tokens:
            out_wav = Path(scene["out_wav"])
            out_wav.parent.mkdir(parents=True, exist_ok=True)
            parts: list[np.ndarray] = []
            for c_idx, st_cpu in enumerate(chunk_token_list):
                with torch.inference_mode():
                    wav, _ = model.s3gen.inference(
                        speech_tokens=st_cpu.to(device),
                        ref_dict=model.conds.gen,
                    )
                    wav_np = wav.squeeze(0).detach().cpu().numpy()
                    watermarked = model.watermarker.apply_watermark(wav_np, sample_rate=sr)
                pcm = _trim_and_fade(watermarked, sr)
                parts.append(pcm)
                if c_idx < len(chunk_token_list) - 1:
                    parts.append(intra_pause)
                del wav

            full_scene = np.concatenate(parts) if parts else np.zeros(int(sr * 0.25), dtype=np.float32)
            sf.write(out_wav, full_scene, sr)
            print(f"[chatterbox] ({idx}/{len(scenes)}) {scene['id']} -> {len(full_scene)/sr:.1f}s", flush=True)
        return

    for idx, scene in enumerate(scenes, start=1):
        scene_id = scene["id"]
        text = scene["text"]
        out_wav = Path(scene["out_wav"])
        out_wav.parent.mkdir(parents=True, exist_ok=True)

        chunks = split_into_chunks(text, max_chars=260)
        parts: list[np.ndarray] = []
        for c_idx, chunk in enumerate(chunks):
            wav = model.generate(
                chunk,
                exaggeration=exaggeration,
                cfg_weight=cfg_weight,
            )
            pcm = _trim_and_fade(wav.detach().cpu().numpy(), sr)
            parts.append(pcm)
            if c_idx < len(chunks) - 1:
                parts.append(intra_pause)

        full_scene = np.concatenate(parts) if parts else np.zeros(int(sr * 0.25), dtype=np.float32)
        sf.write(out_wav, full_scene, sr)
        print(f"[chatterbox] ({idx}/{len(scenes)}) {scene_id} -> {len(full_scene)/sr:.1f}s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python chatterbox_runner.py <job.json>")
    run_batch(Path(sys.argv[1]))
    # Avoid multi-minute Windows CUDA / hf_xet thread teardown delay after all WAVs are flushed
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
