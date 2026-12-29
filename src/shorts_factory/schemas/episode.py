from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


VideoFormat = Literal["short", "long"]
CameraMotion = Literal["zoom_in", "zoom_out", "pan_left", "pan_right"]
SfxCue = Literal["none", "whoosh", "impact", "riser", "click"]
GraphVisualType = Literal[
    "hook_counter",
    "bar_chart",
    "line_reveal",
    "split_vs",
    "chapter_title",
    "dual_line_reveal",
    "timeline_milestones",
    "stat_grid",
    "scale_race",
    "progress_era_counter",
]
EpisodeStatus = Literal["draft", "reviewed", "approved", "rejected", "rendered", "published"]


class WordTimestamp(BaseModel):
    word: str
    start: float
    end: float


class VisualScene(BaseModel):
    id: str
    narration: str = Field(min_length=5)
    badge_label: str = ""
    image_prompt: str = Field(min_length=10)
    animation_preset: str = ""
    camera_motion: CameraMotion = "zoom_in"
    sfx_cue: SfxCue = "whoosh"
    asset_file: str | None = None


class GraphDataPoint(BaseModel):
    label: str
    value: float
    display_value: str | None = None
    sublabel: str = ""
    color: str | None = None
    series: str = ""


class GraphScene(BaseModel):
    id: str
    narration: str = Field(min_length=5)
    visual_type: GraphVisualType
    headline: str
    subtitle: str = ""
    unit: str = ""
    highlight_label: str = ""
    points: list[GraphDataPoint] = Field(min_length=1)
    sfx_cue: SfxCue = "click"


class ChapterSpec(BaseModel):
    id: str
    title: str
    scenes: list[VisualScene] = Field(default_factory=list)
    graph_scenes: list[GraphScene] = Field(default_factory=list)

    @property
    def full_narration(self) -> str:
        if self.scenes:
            return " ".join(s.narration.strip() for s in self.scenes)
        return " ".join(s.narration.strip() for s in self.graph_scenes)


class CritiqueResult(BaseModel):
    passed: bool
    score: float = Field(ge=0.0, le=10.0)
    hook_score: float = Field(ge=0.0, le=10.0)
    ypp_safety_score: float = Field(ge=0.0, le=10.0)
    pacing_score: float = Field(ge=0.0, le=10.0)
    word_count: int = 0
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class EpisodeSpec(BaseModel):
    episode_id: str
    channel: str
    format: VideoFormat = "short"
    title: str = Field(min_length=5, max_length=100)
    description: str = ""
    hashtags: list[str] = Field(default_factory=list)
    topic_slug: str = ""
    source_data_note: str = ""
    related_episode_id: str = ""
    pinned_comment: str = ""
    status: EpisodeStatus = "draft"
    approved_by_human: bool = False
    human_notes: str = ""
    critique: CritiqueResult | None = None

    # Short-form or flat graph scenes (one of scenes or graph_scenes populated)
    scenes: list[VisualScene] = Field(default_factory=list)
    graph_scenes: list[GraphScene] = Field(default_factory=list)

    # Long-form chaptered structure (8-10 min focused native documentaries)
    chapters: list[ChapterSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_content_present(self) -> EpisodeSpec:
        if self.format == "short":
            if not self.scenes and not self.graph_scenes:
                raise ValueError("Short episode must define either 'scenes' or 'graph_scenes'.")
        else:
            if not self.chapters and not self.scenes and not self.graph_scenes:
                raise ValueError("Long episode must define 'chapters' (or scenes).")
        return self

    @property
    def full_narration(self) -> str:
        if self.chapters:
            return " ".join(c.full_narration for c in self.chapters)
        if self.scenes:
            return " ".join(s.narration.strip() for s in self.scenes)
        return " ".join(s.narration.strip() for s in self.graph_scenes)

    @property
    def word_count(self) -> int:
        return len(self.full_narration.split())

    @property
    def resolution(self) -> tuple[int, int]:
        return (1080, 1920) if self.format == "short" else (1920, 1080)
