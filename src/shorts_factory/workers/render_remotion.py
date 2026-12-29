from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from shorts_factory.config import ChannelConfig, ProfileConfig
from shorts_factory.schemas.episode import GraphScene, VideoFormat, VisualScene, WordTimestamp
from shorts_factory.workers.media_utils import find_ffmpeg
from shorts_factory.workers.render_ffmpeg import mix_audio_tracks
from shorts_factory.workers.tts import SceneAudioResult


def build_remotion_props(
    graph_scenes: list[GraphScene],
    scene_timings: list[SceneAudioResult],
    words: list[WordTimestamp],
    channel: ChannelConfig,
    fps: int,
    video_format: VideoFormat,
    source_note: str,
    audio_public_name: str,
) -> dict:
    timed_scenes = []
    for gs, timing in zip(graph_scenes, scene_timings):
        start_frame = int(round(timing.start_sec * fps))
        duration_frames = max(15, int(round(timing.duration_sec * fps)))
        timed_scenes.append(
            {
                "id": gs.id,
                "visual_type": gs.visual_type,
                "headline": gs.headline,
                "subtitle": gs.subtitle,
                "unit": gs.unit,
                "highlight_label": gs.highlight_label,
                "points": [p.model_dump() for p in gs.points],
                "startFrame": start_frame,
                "durationFrames": duration_frames,
            }
        )

    total_sec = scene_timings[-1].end_sec if scene_timings else 10.0
    total_frames = max(60, int(round(total_sec * fps)) + 6)

    return {
        "format": video_format,
        "fps": fps,
        "totalFrames": total_frames,
        "channelName": channel.display_name,
        "sourceNote": source_note,
        "accentColor": channel.visual.accent_color,
        "secondaryColor": channel.visual.secondary_color,
        "dangerColor": channel.visual.danger_color,
        "bgColor": channel.visual.bg_color,
        "captionHighlight": channel.visual.caption_highlight,
        "fontFamily": channel.visual.font_family,
        "audioSrc": audio_public_name,
        "scenes": timed_scenes,
        "words": [w.model_dump() for w in words],
    }


def _find_system_browser() -> str | None:
    """Locates system Chrome/Edge/Chromium to avoid OneDrive/Windows headless-shell spawn issues."""
    env_override = os.environ.get("REMOTION_BROWSER_EXECUTABLE")
    if env_override and Path(env_override).exists():
        return env_override
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def render_remotion_episode(
    graph_scenes: list[GraphScene],
    scene_timings: list[SceneAudioResult],
    words: list[WordTimestamp],
    narration_wav: Path,
    channel: ChannelConfig,
    profile: ProfileConfig,
    repo_root: Path,
    work_dir: Path,
    out_mp4: Path,
    video_format: VideoFormat = "short",
    source_note: str = "",
) -> Path:
    """Mixes studio audio + SFX, passes synced JSON props into Remotion CLI, and renders MP4."""
    remotion_dir = repo_root / "remotion"
    public_dir = remotion_dir / "public"
    public_dir.mkdir(parents=True, exist_ok=True)

    total_duration = scene_timings[-1].end_sec if scene_timings else 10.0
    mixed_wav = work_dir / "audio_mixed.wav"
    mix_audio_tracks(
        narration_wav=narration_wav,
        scene_timings=scene_timings,
        sfx_cues=[gs.sfx_cue for gs in graph_scenes],
        total_duration=total_duration,
        assets_dir=repo_root / "assets",
        out_wav=mixed_wav,
        music_key=channel.voice.music_bed,
        bass_boost_db=channel.voice.bass_boost_db,
        treble_boost_db=channel.voice.treble_boost_db,
    )

    audio_public_name = f"render_audio_{work_dir.name}.wav"
    public_audio_path = public_dir / audio_public_name
    shutil.copy2(mixed_wav, public_audio_path)

    props = build_remotion_props(
        graph_scenes=graph_scenes,
        scene_timings=scene_timings,
        words=words,
        channel=channel,
        fps=profile.render.fps,
        video_format=video_format,
        source_note=source_note,
        audio_public_name=audio_public_name,
    )
    props_path = work_dir / "remotion_props.json"
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    npx_bin = shutil.which("npx.cmd") or shutil.which("npx") or "npx"

    # Ensure Remotion can find ffmpeg if WinGet PATH isn't refreshed in parent shell
    env = os.environ.copy()
    ffmpeg_dir = str(Path(find_ffmpeg()).parent)
    env["PATH"] = f"{ffmpeg_dir}{os.pathsep}{env.get('PATH', '')}"

    cmd = [
        npx_bin,
        "remotion",
        "render",
        "src/index.ts",
        "GraphShort",
        str(out_mp4.resolve()),
        f"--props={props_path.resolve()}",
        f"--concurrency={profile.render.remotion_concurrency}",
        "--log=error",
    ]
    browser_exe = _find_system_browser()
    if browser_exe:
        cmd.append(f"--browser-executable={browser_exe}")

    try:
        subprocess.run(cmd, cwd=str(remotion_dir), env=env, check=True)
    finally:
        public_audio_path.unlink(missing_ok=True)

    if not out_mp4.exists():
        raise RuntimeError(f"Remotion render finished without producing output file: {out_mp4}")

    return out_mp4


def render_cartoon_episode(
    scenes: list[VisualScene],
    scene_timings: list[SceneAudioResult],
    words: list[WordTimestamp],
    narration_wav: Path,
    channel: ChannelConfig,
    profile: ProfileConfig,
    repo_root: Path,
    work_dir: Path,
    out_mp4: Path,
    video_format: VideoFormat = "short",
) -> Path:
    """Renders 2D retro cartoon animated scenes (CartoonInfra) via Remotion + studio audio mix."""
    remotion_dir = repo_root / "remotion"
    public_dir = remotion_dir / "public"
    public_dir.mkdir(parents=True, exist_ok=True)

    total_duration = scene_timings[-1].end_sec if scene_timings else 10.0
    mixed_wav = work_dir / "audio_mixed.wav"
    mix_audio_tracks(
        narration_wav=narration_wav,
        scene_timings=scene_timings,
        sfx_cues=[s.sfx_cue for s in scenes],
        total_duration=total_duration,
        assets_dir=repo_root / "assets",
        out_wav=mixed_wav,
        music_key=channel.voice.music_bed,
        bass_boost_db=channel.voice.bass_boost_db,
        treble_boost_db=channel.voice.treble_boost_db,
    )

    audio_public_name = f"cartoon_audio_{work_dir.name}.wav"
    public_audio_path = public_dir / audio_public_name
    shutil.copy2(mixed_wav, public_audio_path)

    fps = profile.render.fps
    timed_scenes = []
    for s, timing in zip(scenes, scene_timings):
        timed_scenes.append(
            {
                "id": s.id,
                "badge_label": s.badge_label,
                "animation_preset": s.animation_preset or s.id,
                "startFrame": int(round(timing.start_sec * fps)),
                "durationFrames": max(15, int(round(timing.duration_sec * fps))),
            }
        )

    total_frames = max(60, int(round(total_duration * fps)) + 6)
    props = {
        "format": video_format,
        "fps": fps,
        "totalFrames": total_frames,
        "channelName": channel.display_name,
        "accentColor": channel.visual.accent_color,
        "secondaryColor": channel.visual.secondary_color,
        "captionHighlight": channel.visual.caption_highlight,
        "fontFamily": channel.visual.font_family,
        "audioSrc": audio_public_name,
        "scenes": timed_scenes,
        "words": [w.model_dump() for w in words],
    }
    props_path = work_dir / "cartoon_props.json"
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    npx_bin = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    env = os.environ.copy()
    ffmpeg_dir = str(Path(find_ffmpeg()).parent)
    env["PATH"] = f"{ffmpeg_dir}{os.pathsep}{env.get('PATH', '')}"

    cmd = [
        npx_bin,
        "remotion",
        "render",
        "src/index.ts",
        "CartoonInfra",
        str(out_mp4.resolve()),
        f"--props={props_path.resolve()}",
        f"--concurrency={profile.render.remotion_concurrency}",
        "--log=error",
    ]
    browser_exe = _find_system_browser()
    if browser_exe:
        cmd.append(f"--browser-executable={browser_exe}")

    try:
        subprocess.run(cmd, cwd=str(remotion_dir), env=env, check=True)
    finally:
        public_audio_path.unlink(missing_ok=True)

    if not out_mp4.exists():
        raise RuntimeError(f"Remotion CartoonInfra render did not produce output file: {out_mp4}")

    return out_mp4
