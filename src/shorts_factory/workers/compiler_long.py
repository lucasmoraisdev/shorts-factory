from __future__ import annotations

import subprocess
from pathlib import Path

from shorts_factory.config import ChannelConfig, ProfileConfig
from shorts_factory.workers.media_utils import find_ffmpeg, probe_duration, resolve_video_codec


def _fmt_timestamp(sec: float) -> str:
    total = int(round(sec))
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


def compile_shorts_to_long_16x9(
    short_files: list[tuple[str, Path]],
    channel: ChannelConfig,
    profile: ProfileConfig,
    work_dir: Path,
    out_mp4: Path,
) -> tuple[Path, Path]:
    """
    Compiles multiple 9:16 Shorts into a polished 1920x1080 widescreen compilation
    with blurred ambient side-fill and auto-generated YouTube chapter timestamps.
    """
    if not short_files:
        raise ValueError("No short MP4 files provided for compilation.")

    ffmpeg = find_ffmpeg()
    codec = resolve_video_codec(profile.render.video_codec)
    seg_dir = work_dir / "compile_segments"
    seg_dir.mkdir(parents=True, exist_ok=True)

    converted: list[Path] = []
    chapters_lines: list[str] = []
    cursor = 0.0

    for idx, (title, mp4_path) in enumerate(short_files):
        dur = probe_duration(mp4_path)
        chapters_lines.append(f"{_fmt_timestamp(cursor)} {title}")
        seg_out = seg_dir / f"seg_{idx:03d}.mp4"

        # Convert vertical 9:16 onto blurred widescreen 1920x1080 canvas with sharp center frame
        vf = (
            "[0:v]split=2[bg][fg];"
            "[bg]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=24:6,eq=brightness=-0.18[bgb];"
            "[fg]scale=-2:1080[fgc];"
            "[bgb][fgc]overlay=(W-w)/2:(H-h)/2,format=yuv420p[vout]"
        )
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(mp4_path),
                "-filter_complex",
                vf,
                "-map",
                "[vout]",
                "-map",
                "0:a?",
                "-c:v",
                codec,
                "-pix_fmt",
                "yuv420p",
                "-r",
                str(profile.render.fps),
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(seg_out),
            ],
            check=True,
        )
        converted.append(seg_out)
        cursor += dur

    concat_txt = work_dir / "compile_concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in converted) + "\n",
        encoding="utf-8",
    )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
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
            str(concat_txt),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        check=True,
    )

    chapters_path = out_mp4.with_suffix(".chapters.txt")
    chapters_path.write_text(
        f"{channel.display_name} — Full Compilation\n\nChapters:\n" + "\n".join(chapters_lines) + "\n",
        encoding="utf-8",
    )
    return out_mp4, chapters_path


def concat_chapter_videos(
    chapter_videos: list[tuple[str, Path]],
    out_mp4: Path,
    work_dir: Path,
) -> tuple[Path, Path]:
    """Stitches native 16:9 chapter MP4s into a single 20-40 min documentary + chapters file."""
    ffmpeg = find_ffmpeg()
    chapters_lines: list[str] = []
    cursor = 0.0
    for title, mp4_path in chapter_videos:
        chapters_lines.append(f"{_fmt_timestamp(cursor)} {title}")
        cursor += probe_duration(mp4_path)

    concat_txt = work_dir / "chapters_concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for _, p in chapter_videos) + "\n",
        encoding="utf-8",
    )
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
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
            str(concat_txt),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    chapters_path = out_mp4.with_suffix(".chapters.txt")
    chapters_path.write_text("\n".join(chapters_lines) + "\n", encoding="utf-8")
    return out_mp4, chapters_path
