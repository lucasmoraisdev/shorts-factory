from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


def find_repo_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "pyproject.toml").exists() and (candidate / "channels").exists():
            return candidate
    return current


class LLMSettings(BaseModel):
    provider: Literal["manual_batch", "ollama", "gemini", "openai"] = "manual_batch"
    model: str = "gemini-2.5-flash"
    base_url: str = ""


class TTSSettings(BaseModel):
    provider: Literal["chatterbox", "kokoro_onnx", "edge_tts", "elevenlabs"] = "chatterbox"
    speed: float = 1.08
    device: str = "auto"


class SubtitleSettings(BaseModel):
    provider: Literal["faster_whisper"] = "faster_whisper"
    model_size: str = "small.en"
    device: str = "auto"
    compute_type: str = "int8"


class ImageSettings(BaseModel):
    provider: Literal["folder_manual", "comfyui_flux", "fal_flux", "placeholder"] = "folder_manual"
    comfyui_url: str = "http://127.0.0.1:8188"
    comfyui_workflow: str = "assets/workflows/flux_schnell_9x16.json"
    fal_model: str = "fal-ai/flux/schnell"


class RenderSettings(BaseModel):
    video_codec: str = "h264_nvenc"
    fps: int = 30
    crf: int = 20
    remotion_concurrency: int = 2


class ProfileConfig(BaseModel):
    name: str
    description: str = ""
    llm: LLMSettings = Field(default_factory=LLMSettings)
    tts: TTSSettings = Field(default_factory=TTSSettings)
    subtitles: SubtitleSettings = Field(default_factory=SubtitleSettings)
    images: ImageSettings = Field(default_factory=ImageSettings)
    render: RenderSettings = Field(default_factory=RenderSettings)


class ChannelVoice(BaseModel):
    chatterbox_ref_audio: str = ""
    chatterbox_exaggeration: float = 0.42
    chatterbox_cfg_weight: float = 0.50
    kokoro_voice: str = "am_michael"
    edge_voice: str = "en-US-BrianMultilingualNeural"
    speed: float = 1.08
    bass_boost_db: float = 2.0
    treble_boost_db: float = 1.0
    music_bed: str = "ambient_tech"


class ChannelVisual(BaseModel):
    style_guide: str = ""
    animation_style: str = ""
    transition_style: str = "iris_wipe"
    font_family: str = "'Bahnschrift', 'Segoe UI', 'Arial', system-ui, sans-serif"
    accent_color: str = "#38BDF8"
    secondary_color: str = "#F59E0B"
    danger_color: str = "#EF4444"
    bg_color: str = "#0B1120"
    caption_highlight: str = "#FACC15"
    burn_tech_badge: bool = True


class ChannelEditorial(BaseModel):
    short_target_words: tuple[int, int] = (105, 138)
    long_chapter_words: tuple[int, int] = (380, 480)
    forbidden_patterns: list[str] = Field(default_factory=list)
    contains_synthetic_media: bool = False


class ChannelPublishing(BaseModel):
    daily_slots_utc: list[str] = Field(default_factory=lambda: ["16:30", "23:30"])
    default_hashtags: list[str] = Field(default_factory=lambda: ["#Shorts"])
    category_id: str = "28"
    made_for_kids: bool = False


class ChannelConfig(BaseModel):
    slug: str
    display_name: str
    language: str = "en-US"
    niche: str
    engine: Literal["ffmpeg_visual", "remotion_graph", "remotion_cartoon"]
    voice: ChannelVoice = Field(default_factory=ChannelVoice)
    visual: ChannelVisual = Field(default_factory=ChannelVisual)
    editorial: ChannelEditorial = Field(default_factory=ChannelEditorial)
    publishing: ChannelPublishing = Field(default_factory=ChannelPublishing)


def load_profile(profile_name: str, repo_root: Path | None = None) -> ProfileConfig:
    root = repo_root or find_repo_root()
    path = root / "profiles" / f"{profile_name}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Profile not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ProfileConfig.model_validate(data)


def load_channel(channel_slug: str, repo_root: Path | None = None) -> ChannelConfig:
    root = repo_root or find_repo_root()
    path = root / "channels" / channel_slug / "channel.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Channel config not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ChannelConfig.model_validate(data)


def list_channels(repo_root: Path | None = None) -> list[str]:
    root = repo_root or find_repo_root()
    channels_dir = root / "channels"
    if not channels_dir.exists():
        return []
    return sorted(
        p.name
        for p in channels_dir.iterdir()
        if p.is_dir() and (p / "channel.yaml").exists()
    )
