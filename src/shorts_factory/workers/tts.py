from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np
import soundfile as sf

from shorts_factory.config import ChannelConfig, ProfileConfig
from shorts_factory.workers.media_utils import find_ffmpeg, probe_duration

KOKORO_MODEL_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
)
KOKORO_VOICES_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
)


@dataclass
class SceneAudioResult:
    scene_id: str
    wav_path: Path
    start_sec: float
    end_sec: float
    duration_sec: float


@dataclass
class FullAudioResult:
    combined_wav: Path
    total_duration: float
    scene_timings: list[SceneAudioResult]


def _download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with httpx.Client(follow_redirects=True, timeout=300.0) as client:
        with client.stream("GET", url) as resp:
            resp.raise_for_status()
            with tmp.open("wb") as f:
                for chunk in resp.iter_bytes(chunk_size=1024 * 512):
                    f.write(chunk)
    tmp.replace(dest)


def ensure_kokoro_models(models_dir: Path) -> tuple[Path, Path]:
    kokoro_dir = models_dir / "kokoro"
    model_path = kokoro_dir / "kokoro-v1.0.onnx"
    voices_path = kokoro_dir / "voices-v1.0.bin"
    if not model_path.exists():
        _download_file(KOKORO_MODEL_URL, model_path)
    if not voices_path.exists():
        _download_file(KOKORO_VOICES_URL, voices_path)
    return model_path, voices_path


def normalize_text_for_tts(text: str) -> str:
    """Expands dotted acronyms that local TTS engines (Kokoro/espeak-ng) often mispronounce."""
    replacements = [
        (r"\bU\.S\.A\.", "United States"),
        (r"\bU\.S\.", "United States"),
        (r"\bU\.K\.", "United Kingdom"),
    ]
    out = text
    for pattern, repl in replacements:
        out = re.sub(pattern, repl, out)
    return out


class TTSWorker:
    """Generates scene-aligned neural voiceover locally via Chatterbox (default) or Kokoro/Edge-TTS/ElevenLabs."""

    def __init__(self, profile: ProfileConfig, repo_root: Path) -> None:
        self.profile = profile
        self.repo_root = repo_root
        self._kokoro = None

    @staticmethod
    def _default_chatterbox_venv_dir() -> Path:
        if os.name == "nt":
            base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
        else:
            base = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache"))
        return base / "shorts-factory" / "chatterbox-venv"

    def _ensure_chatterbox_python(self) -> Path:
        """Returns the Python executable for the isolated Chatterbox (Python 3.11 + CUDA) runtime."""
        env_override = os.environ.get("CHATTERBOX_PYTHON", "").strip()
        if env_override and Path(env_override).exists():
            return Path(env_override)

        venv_dir = self._default_chatterbox_venv_dir()
        py_exe = venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if py_exe.exists():
            return py_exe

        uv_bin = shutil.which("uv")
        if not uv_bin:
            raise RuntimeError(
                "Chatterbox runtime not found and 'uv' is not on PATH. "
                "Install uv or set CHATTERBOX_PYTHON to a Python 3.11 interpreter with chatterbox-tts."
            )

        venv_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [uv_bin, "venv", str(venv_dir), "--python", "3.11", "--link-mode=copy"],
            check=True,
        )
        subprocess.run(
            [
                uv_bin,
                "pip",
                "install",
                "--python",
                str(py_exe),
                "--link-mode=copy",
                "setuptools<81",
                "chatterbox-tts",
                "soundfile",
                "hf_xet",
            ],
            check=True,
        )
        # Upgrade torch/torchaudio to CUDA 12.4 wheels automatically when an NVIDIA GPU is present
        has_nvidia = shutil.which("nvidia-smi") is not None
        if has_nvidia:
            subprocess.run(
                [
                    uv_bin,
                    "pip",
                    "install",
                    "--python",
                    str(py_exe),
                    "--link-mode=copy",
                    "--reinstall",
                    "--no-deps",
                    "torch==2.6.0+cu124",
                    "torchaudio==2.6.0+cu124",
                    "--index-url",
                    "https://download.pytorch.org/whl/cu124",
                ],
                check=True,
            )
        return py_exe

    def _synthesize_chatterbox_batch(
        self,
        scenes: list[tuple[str, str]],
        channel: ChannelConfig,
        audio_dir: Path,
    ) -> list[Path]:
        """Runs all scenes in a single Chatterbox process so GPU weights & speaker reference load once."""
        py_exe = self._ensure_chatterbox_python()
        runner_script = Path(__file__).with_name("chatterbox_runner.py")

        ref_rel = (channel.voice.chatterbox_ref_audio or "").strip()
        ref_path = ""
        if ref_rel:
            candidate = Path(ref_rel)
            if not candidate.is_absolute():
                candidate = self.repo_root / candidate
            if candidate.exists():
                ref_path = str(candidate.resolve())

        out_paths: list[Path] = []
        job_scenes: list[dict[str, str]] = []
        for idx, (scene_id, narration) in enumerate(scenes):
            wav_path = audio_dir / f"{idx:02d}_{scene_id}.wav"
            out_paths.append(wav_path)
            job_scenes.append(
                {
                    "id": scene_id,
                    "text": normalize_text_for_tts(narration),
                    "out_wav": str(wav_path.resolve()),
                }
            )

        job_path = audio_dir / "chatterbox_job.json"
        job_payload = {
            "audio_prompt_path": ref_path,
            "exaggeration": channel.voice.chatterbox_exaggeration,
            "cfg_weight": channel.voice.chatterbox_cfg_weight,
            "device": self.profile.tts.device,
            "scenes": job_scenes,
        }
        job_path.write_text(json.dumps(job_payload, indent=2), encoding="utf-8")

        env = os.environ.copy()
        env.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        env["PYTHONUNBUFFERED"] = "1"
        subprocess.run([str(py_exe), "-u", str(runner_script), str(job_path)], check=True, env=env)
        return out_paths

    def _get_kokoro(self):
        if self._kokoro is None:
            import espeakng_loader
            from kokoro_onnx import EspeakConfig, Kokoro

            model_path, voices_path = ensure_kokoro_models(self.repo_root / "models")
            # Mirror espeak-ng runtime into an ASCII-safe cache directory so Windows paths
            # with accents (e.g. "Área de Trabalho") never break the native espeak-ng DLL.
            base_cache = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "shorts-factory" / "espeak-ng"
            dst_data = base_cache / "espeak-ng-data"
            dst_dll = base_cache / Path(espeakng_loader.get_library_path()).name
            base_cache.mkdir(parents=True, exist_ok=True)
            if not dst_data.exists():
                shutil.copytree(espeakng_loader.get_data_path(), dst_data)
            if not dst_dll.exists():
                shutil.copy2(espeakng_loader.get_library_path(), dst_dll)

            espeak_cfg = EspeakConfig(lib_path=str(dst_dll), data_path=str(dst_data))
            self._kokoro = Kokoro(str(model_path), str(voices_path), espeak_config=espeak_cfg)
        return self._kokoro

    def _synthesize_kokoro(self, text: str, voice: str, speed: float, lang: str, out_wav: Path) -> None:
        kokoro = self._get_kokoro()
        kokoro_lang = "en-us" if lang.lower().startswith("en") else lang.lower()
        clean_text = normalize_text_for_tts(text)
        samples, sample_rate = kokoro.create(clean_text, voice=voice, speed=speed, lang=kokoro_lang)
        # Trim trailing/leading near-silence gently so pacing stays tight
        audio = np.asarray(samples, dtype=np.float32)
        non_silent = np.where(np.abs(audio) > 0.008)[0]
        if len(non_silent) > 0:
            pad = int(sample_rate * 0.04)
            start = max(0, int(non_silent[0]) - pad)
            end = min(len(audio), int(non_silent[-1]) + pad)
            audio = audio[start:end]
        sf.write(out_wav, audio, sample_rate)

    def _synthesize_edge(self, text: str, voice: str, speed: float, out_wav: Path) -> None:
        import edge_tts

        rate_pct = int(round((speed - 1.0) * 100))
        rate_str = f"{rate_pct:+d}%"
        tmp_mp3 = out_wav.with_suffix(".mp3")

        async def _run() -> None:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate_str)
            await comm.save(str(tmp_mp3))

        asyncio.run(_run())
        ffmpeg = find_ffmpeg()
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(tmp_mp3),
                "-ar",
                "24000",
                "-ac",
                "1",
                str(out_wav),
            ],
            check=True,
        )
        tmp_mp3.unlink(missing_ok=True)

    def _synthesize_elevenlabs(self, text: str, voice_id: str, out_wav: Path) -> None:
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            raise RuntimeError("Set ELEVENLABS_API_KEY in .env to use elevenlabs TTS provider.")
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {"xi-api-key": api_key, "Content-Type": "application/json"}
        payload = {"text": text, "model_id": "eleven_multilingual_v2"}
        tmp_mp3 = out_wav.with_suffix(".mp3")
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            tmp_mp3.write_bytes(resp.content)
        ffmpeg = find_ffmpeg()
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", str(tmp_mp3), "-ar", "24000", "-ac", "1", str(out_wav)],
            check=True,
        )
        tmp_mp3.unlink(missing_ok=True)

    def synthesize_scenes(
        self,
        scenes: list[tuple[str, str]],
        channel: ChannelConfig,
        work_dir: Path,
        pause_between_scenes: float | None = None,
    ) -> FullAudioResult:
        audio_dir = work_dir / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)

        provider = self.profile.tts.provider
        speed = channel.voice.speed or self.profile.tts.speed
        target_sr = 24000
        effective_pause = (
            pause_between_scenes
            if pause_between_scenes is not None
            else (0.22 if provider == "chatterbox" else 0.14)
        )

        combined_chunks: list[np.ndarray] = []
        timings: list[SceneAudioResult] = []
        cursor = 0.0
        pause_samples = np.zeros(int(target_sr * effective_pause), dtype=np.float32)

        chatterbox_wavs: list[Path] = []
        if provider == "chatterbox":
            chatterbox_wavs = self._synthesize_chatterbox_batch(scenes, channel, audio_dir)

        for idx, (scene_id, narration) in enumerate(scenes):
            wav_path = chatterbox_wavs[idx] if provider == "chatterbox" else (audio_dir / f"{idx:02d}_{scene_id}.wav")
            clean_narration = normalize_text_for_tts(narration)
            if provider == "chatterbox":
                pass  # already synthesized in batch above
            elif provider == "kokoro_onnx":
                try:
                    self._synthesize_kokoro(
                        clean_narration,
                        voice=channel.voice.kokoro_voice,
                        speed=speed,
                        lang=channel.language,
                        out_wav=wav_path,
                    )
                except Exception:
                    # Graceful fallback to edge_tts if kokoro fails
                    self._synthesize_edge(clean_narration, voice=channel.voice.edge_voice, speed=speed, out_wav=wav_path)
            elif provider == "edge_tts":
                self._synthesize_edge(clean_narration, voice=channel.voice.edge_voice, speed=speed, out_wav=wav_path)
            elif provider == "elevenlabs":
                voice_id = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB")
                self._synthesize_elevenlabs(clean_narration, voice_id=voice_id, out_wav=wav_path)
            else:
                raise ValueError(f"Unknown TTS provider: {provider}")

            data, sr = sf.read(wav_path, dtype="float32")
            if data.ndim > 1:
                data = data.mean(axis=1)
            if sr != target_sr:
                # Resample linearly to keep exact 24kHz concatenation
                new_len = int(round(len(data) * target_sr / sr))
                data = np.interp(
                    np.linspace(0, len(data) - 1, new_len),
                    np.arange(len(data)),
                    data,
                ).astype(np.float32)
                sf.write(wav_path, data, target_sr)

            dur = len(data) / float(target_sr)
            start_sec = cursor
            end_sec = cursor + dur
            combined_chunks.append(data)

            if idx < len(scenes) - 1:
                combined_chunks.append(pause_samples)
                end_sec_with_pause = end_sec + effective_pause
            else:
                end_sec_with_pause = end_sec + 0.25
                combined_chunks.append(np.zeros(int(target_sr * 0.25), dtype=np.float32))

            timings.append(
                SceneAudioResult(
                    scene_id=scene_id,
                    wav_path=wav_path,
                    start_sec=round(start_sec, 4),
                    end_sec=round(end_sec_with_pause, 4),
                    duration_sec=round(end_sec_with_pause - start_sec, 4),
                )
            )
            cursor = end_sec_with_pause

        combined_wav = audio_dir / "narration_full.wav"
        full_audio = np.concatenate(combined_chunks) if combined_chunks else np.zeros(target_sr, dtype=np.float32)
        sf.write(combined_wav, full_audio, target_sr)
        total_duration = probe_duration(combined_wav)
        return FullAudioResult(
            combined_wav=combined_wav,
            total_duration=total_duration,
            scene_timings=timings,
        )
