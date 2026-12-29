from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from shorts_factory.config import ChannelConfig, ProfileConfig
from shorts_factory.schemas.episode import VideoFormat, VisualScene
from shorts_factory.workers.media_utils import (
    ensure_default_audio_assets,
    find_ffmpeg,
    resolve_video_codec,
)
from shorts_factory.workers.tts import SceneAudioResult


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    c = hex_color.lstrip("#")
    if len(c) != 6:
        return (56, 189, 248, alpha)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _escape_ffmpeg_filter_path(path: Path) -> str:
    # FFmpeg filtergraph escaping on Windows (forward slashes + escaped drive colon)
    s = path.resolve().as_posix()
    return s.replace(":", r"\:").replace("'", r"\'")


def prepare_styled_frame(
    raw_image: Path,
    out_image: Path,
    scene: VisualScene,
    channel: ChannelConfig,
    video_format: VideoFormat = "short",
) -> Path:
    """Center-crops to target resolution, adds subtle vignette + clean technical badge overlay."""
    w, h = (1080, 1920) if video_format == "short" else (1920, 1080)
    base = Image.open(raw_image).convert("RGBA")
    base = ImageOps.fit(base, (w, h), method=Image.Resampling.LANCZOS)

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Top and bottom dark readability gradients (keeps captions and badge super crisp)
    top_h = int(h * 0.16)
    for y in range(top_h):
        alpha = int(170 * (1.0 - y / top_h))
        draw.line([(0, y), (w, y)], fill=(6, 10, 20, alpha))

    bot_h = int(h * 0.34) if video_format == "short" else int(h * 0.24)
    for i in range(bot_h):
        y = h - bot_h + i
        alpha = int(215 * (i / bot_h))
        draw.line([(0, y), (w, y)], fill=(6, 10, 20, alpha))

    # Channel badge top-left (exact textbbox sizing)
    accent = _hex_to_rgba(channel.visual.accent_color, 255)
    font_small = _load_font(26 if video_format == "short" else 24)
    top_y = 92 if video_format == "short" else 38
    ch_label = channel.display_name.upper()
    ch_bbox = draw.textbbox((0, 0), ch_label, font=font_small)
    ch_tw = ch_bbox[2] - ch_bbox[0]
    draw.rounded_rectangle(
        [54, top_y, 98 + ch_tw + 28, top_y + 50],
        radius=24,
        fill=(10, 18, 34, 215),
        outline=accent,
        width=2,
    )
    draw.ellipse([72, top_y + 18, 86, top_y + 32], fill=accent)
    draw.text((98, top_y + 10), ch_label, fill=(241, 245, 249, 255), font=font_small)

    # Scene technical callout pill
    if channel.visual.burn_tech_badge and scene.badge_label:
        badge_font = _load_font(34 if video_format == "short" else 30)
        badge_text = scene.badge_label.upper()
        bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        bx = 54
        by = top_y + 72
        draw.rounded_rectangle(
            [bx, by, bx + tw + 44, by + th + 28],
            radius=14,
            fill=(15, 23, 42, 225),
            outline=_hex_to_rgba(channel.visual.secondary_color, 255),
            width=3,
        )
        draw.text((bx + 22, by + 12), badge_text, fill=(254, 243, 199, 255), font=badge_font)

    composed = Image.alpha_composite(base, overlay).convert("RGB")
    out_image.parent.mkdir(parents=True, exist_ok=True)
    composed.save(out_image, format="PNG")
    return out_image


def mix_audio_tracks(
    narration_wav: Path,
    scene_timings: list[SceneAudioResult],
    sfx_cues: list[str],
    total_duration: float,
    assets_dir: Path,
    out_wav: Path,
    music_key: str = "ambient_tech",
    bass_boost_db: float = 2.0,
    treble_boost_db: float = 1.0,
) -> Path:
    """Mixes normalized narration (-14 LUFS) + looped ambient bed (-22 dB) + scene transition SFX."""
    ffmpeg = find_ffmpeg()
    audio_assets = ensure_default_audio_assets(assets_dir)
    music_path = audio_assets[music_key]

    inputs = ["-i", str(narration_wav), "-stream_loop", "-1", "-i", str(music_path)]
    filter_parts = [
        f"[0:a]bass=g={bass_boost_db:.1f}:f=110:w=0.6,treble=g={treble_boost_db:.1f}:f=5500:w=0.6,loudnorm=I=-14:TP=-1.5:LRA=11[voice]",
        f"[1:a]atrim=0:{total_duration:.3f},volume=0.14[bed]",
    ]
    mix_labels = ["[voice]", "[bed]"]

    input_idx = 2
    for timing, cue in zip(scene_timings, sfx_cues):
        if cue == "none" or cue not in audio_assets:
            continue
        sfx_path = audio_assets[cue]
        delay_ms = max(0, int(round(timing.start_sec * 1000)))
        inputs.extend(["-i", str(sfx_path)])
        label = f"[sfx{input_idx}]"
        filter_parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume=0.28{label}")
        mix_labels.append(label)
        input_idx += 1

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=2:normalize=0[aout]"
    )

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[aout]",
        "-ar",
        "44100",
        "-ac",
        "2",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True)
    return out_wav


def render_visual_episode(
    scenes: list[VisualScene],
    scene_images: list[Path],
    scene_timings: list[SceneAudioResult],
    narration_wav: Path,
    ass_path: Path,
    channel: ChannelConfig,
    profile: ProfileConfig,
    repo_root: Path,
    work_dir: Path,
    out_mp4: Path,
    video_format: VideoFormat = "short",
) -> Path:
    """Renders scenes with Ken Burns motion, mixes 3-layer audio, burns ASS captions via NVENC/x264."""
    ffmpeg = find_ffmpeg()
    fps = profile.render.fps
    w, h = (1080, 1920) if video_format == "short" else (1920, 1080)
    codec = resolve_video_codec(profile.render.video_codec)

    clips_dir = work_dir / "clips"
    styled_dir = work_dir / "styled"
    clips_dir.mkdir(parents=True, exist_ok=True)
    styled_dir.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for idx, (scene, raw_img, timing) in enumerate(zip(scenes, scene_images, scene_timings)):
        styled = prepare_styled_frame(
            raw_image=raw_img,
            out_image=styled_dir / f"{idx:02d}_{scene.id}.png",
            scene=scene,
            channel=channel,
            video_format=video_format,
        )
        frames = max(fps, int(round(timing.duration_sec * fps)))
        clip_out = clips_dir / f"{idx:02d}_{scene.id}.mp4"

        # Smooth Ken Burns motion (upscale slightly then zoompan)
        if scene.camera_motion == "zoom_out":
            z_expr = f"max(1.0,1.12-0.12*on/{frames})"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif scene.camera_motion == "pan_left":
            z_expr = "1.10"
            x_expr = f"(iw-iw/zoom)*(1-on/{frames})"
            y_expr = "ih/2-(ih/zoom/2)"
        elif scene.camera_motion == "pan_right":
            z_expr = "1.10"
            x_expr = f"(iw-iw/zoom)*(on/{frames})"
            y_expr = "ih/2-(ih/zoom/2)"
        else:
            # zoom_in default
            z_expr = f"min(1.12,1.0+0.12*on/{frames})"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"

        vf = (
            f"scale={w*2}:{h*2}:flags=lanczos,"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={w}x{h}:fps={fps},"
            f"format=yuv420p"
        )
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-loop",
            "1",
            "-i",
            str(styled),
            "-vf",
            vf,
            "-t",
            f"{timing.duration_sec:.3f}",
            "-c:v",
            codec,
            "-pix_fmt",
            "yuv420p",
            str(clip_out),
        ]
        subprocess.run(cmd, check=True)
        clip_paths.append(clip_out)

    concat_list = work_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths) + "\n",
        encoding="utf-8",
    )
    silent_video = work_dir / "video_silent.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(silent_video),
        ],
        check=True,
    )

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

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ass_escaped = _escape_ffmpeg_filter_path(ass_path)
    cmd_final = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(silent_video),
        "-i",
        str(mixed_wav),
        "-vf",
        f"ass='{ass_escaped}'",
        "-c:v",
        codec,
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd_final, check=True)
    return out_mp4
