from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf


def find_binary(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidates = [
            Path(local_app) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe",
            Path(local_app) / "Microsoft" / "WinGet" / "Packages",
        ]
        if candidates[0].exists():
            return str(candidates[0])
        if candidates[1].exists():
            for exe in candidates[1].rglob(f"{name}.exe"):
                return str(exe)
    raise FileNotFoundError(
        f"'{name}' not found on PATH. Install FFmpeg (winget install Gyan.FFmpeg) and retry."
    )


def find_ffmpeg() -> str:
    return find_binary("ffmpeg")


def find_ffprobe() -> str:
    return find_binary("ffprobe")


def probe_duration(media_path: Path) -> float:
    ffprobe = find_ffprobe()
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def resolve_video_codec(preferred: str = "h264_nvenc") -> str:
    """Tests whether preferred hardware encoder works on this machine; falls back to libx264."""
    if preferred == "libx264":
        return "libx264"
    ffmpeg = find_ffmpeg()
    try:
        subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=256x256:d=0.1",
                "-c:v",
                preferred,
                "-f",
                "null",
                "-",
            ],
            check=True,
            capture_output=True,
        )
        return preferred
    except Exception:
        return "libx264"


def ensure_default_audio_assets(assets_dir: Path) -> dict[str, Path]:
    """Synthesizes clean, royalty-free procedural SFX and subtle ambient beds if not already present."""
    sfx_dir = assets_dir / "sfx"
    music_dir = assets_dir / "music"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    music_dir.mkdir(parents=True, exist_ok=True)

    sr = 44100
    rng = np.random.default_rng(42)

    paths: dict[str, Path] = {
        "whoosh": sfx_dir / "whoosh.wav",
        "impact": sfx_dir / "impact.wav",
        "click": sfx_dir / "click.wav",
        "riser": sfx_dir / "riser.wav",
        "ambient_tech": music_dir / "ambient_tech.wav",
        "ambient_data": music_dir / "ambient_data.wav",
    }

    if not paths["whoosh"].exists():
        t = np.linspace(0, 0.28, int(sr * 0.28), endpoint=False)
        noise = rng.normal(0, 1, len(t))
        # Smooth bandpass-like moving envelope
        env = np.sin(np.pi * t / t[-1]) ** 2
        sweep = np.sin(2 * np.pi * (180 + 520 * (t / t[-1])) * t) * 0.25
        kernel = np.ones(18) / 18.0
        filtered = np.convolve(noise, kernel, mode="same")
        sig = (filtered * 0.35 + sweep) * env * 0.5
        sf.write(paths["whoosh"], sig.astype(np.float32), sr)

    if not paths["impact"].exists():
        t = np.linspace(0, 0.45, int(sr * 0.45), endpoint=False)
        freq = 120 * np.exp(-6.0 * t) + 38
        phase = 2 * np.pi * np.cumsum(freq) / sr
        env = np.exp(-7.5 * t)
        sig = np.sin(phase) * env * 0.75
        sf.write(paths["impact"], sig.astype(np.float32), sr)

    if not paths["click"].exists():
        t = np.linspace(0, 0.06, int(sr * 0.06), endpoint=False)
        sig = (np.sin(2 * np.pi * 1400 * t) * 0.5 + np.sin(2 * np.pi * 2800 * t) * 0.25) * np.exp(-65 * t)
        sf.write(paths["click"], sig.astype(np.float32), sr)

    if not paths["riser"].exists():
        t = np.linspace(0, 0.55, int(sr * 0.55), endpoint=False)
        freq = 220 + 660 * (t / t[-1]) ** 2
        phase = 2 * np.pi * np.cumsum(freq) / sr
        env = (t / t[-1]) ** 1.5 * np.exp(-3 * np.maximum(0, t - 0.45) / 0.1)
        sig = np.sin(phase) * env * 0.35
        sf.write(paths["riser"], sig.astype(np.float32), sr)

    if not paths["ambient_tech"].exists():
        # 60s subtle dark documentary drone (D minor fifth + soft sub pulse)
        dur = 60.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        pulse = 0.65 + 0.35 * np.sin(2 * np.pi * 0.5 * t)
        drone = (
            np.sin(2 * np.pi * 73.42 * t) * 0.28
            + np.sin(2 * np.pi * 110.0 * t) * 0.16
            + np.sin(2 * np.pi * 146.83 * t) * 0.10 * pulse
            + np.sin(2 * np.pi * 220.0 * t) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.125 * t))
        )
        fade = np.minimum(1.0, np.minimum(t / 1.5, (dur - t) / 1.5))
        sf.write(paths["ambient_tech"], (drone * fade * 0.45).astype(np.float32), sr)

    if not paths["ambient_data"].exists():
        # 60s clean rhythmic minimalist data pulse (A minor)
        dur = 60.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        beat = np.exp(-10.0 * (t % 0.5))
        sig = (
            np.sin(2 * np.pi * 110.0 * t) * 0.22
            + np.sin(2 * np.pi * 164.81 * t) * 0.12
            + np.sin(2 * np.pi * 220.0 * t) * 0.14 * beat
            + np.sin(2 * np.pi * 329.63 * t) * 0.06 * np.exp(-14.0 * ((t + 0.25) % 0.5))
        )
        fade = np.minimum(1.0, np.minimum(t / 1.0, (dur - t) / 1.0))
        sf.write(paths["ambient_data"], (sig * fade * 0.45).astype(np.float32), sr)

    return paths
