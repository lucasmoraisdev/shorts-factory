from datetime import datetime, timezone
from pathlib import Path

from shorts_factory.agents import ArtDirectorAgent, MultiAgentOrchestrator, YPPCriticAgent
from shorts_factory.config import load_channel, load_profile
from shorts_factory.publisher import compute_publish_slots
from shorts_factory.schemas.episode import (
    ChapterSpec,
    EpisodeSpec,
    GraphDataPoint,
    GraphScene,
    VisualScene,
    WordTimestamp,
)
from shorts_factory.workers.render_remotion import build_remotion_props
from shorts_factory.workers.tts import SceneAudioResult


def test_configs_and_profiles_load() -> None:
    graph_ch = load_channel("example-data-viz")
    assert graph_ch.engine == "remotion_graph"
    assert graph_ch.voice.chatterbox_exaggeration == 0.42
    assert graph_ch.voice.chatterbox_cfg_weight == 0.50
    assert graph_ch.voice.kokoro_voice == "am_onyx"
    assert graph_ch.visual.animation_style == "dark_editorial_data_viz"

    cartoon_ch = load_channel("example-cartoon-explainer")
    assert cartoon_ch.engine == "remotion_cartoon"
    assert cartoon_ch.voice.kokoro_voice == "am_michael"
    assert cartoon_ch.visual.transition_style == "iris_wipe"

    visual_ch = load_channel("example-visual-story")
    assert visual_ch.engine == "ffmpeg_visual"
    assert visual_ch.visual.burn_tech_badge is True

    assert load_profile("cpu-only").tts.provider == "kokoro_onnx"
    assert load_profile("cpu-only").render.video_codec == "libx264"
    assert load_profile("laptop-4gb").tts.provider == "chatterbox"
    assert load_profile("workstation-gpu").tts.provider == "chatterbox"
    assert load_profile("workstation-gpu").images.provider == "comfyui_flux"


def test_starter_template_episodes_pass_critic() -> None:
    orchestrator = MultiAgentOrchestrator(llm=None)
    for slug in ("example-data-viz", "example-cartoon-explainer", "example-visual-story"):
        channel = load_channel(slug)
        ep_path = Path("channels") / slug / "queue" / "ep_001.json"
        ep = EpisodeSpec.model_validate_json(ep_path.read_text(encoding="utf-8"))
        refined = orchestrator.refine_existing(ep, channel)
        assert refined.critique is not None
        assert refined.critique.passed, f"{slug} failed critique: {refined.critique.issues}"
        assert refined.status == "reviewed"
        assert refined.approved_by_human is False


def test_critic_rejects_cliche_and_ymyl() -> None:
    channel = load_channel("example-data-viz")
    critic = YPPCriticAgent()
    bad_ep = EpisodeSpec(
        episode_id="ep_bad",
        channel=channel.slug,
        format="short",
        title="Bad Script",
        graph_scenes=[
            GraphScene(
                id="s1",
                narration="Hello everyone, today you should buy this stock for guaranteed profit.",
                visual_type="hook_counter",
                headline="Bad",
                points=[GraphDataPoint(label="X", value=10)],
            )
        ],
    )
    res = critic.critique(bad_ep, channel)
    assert not res.passed
    assert res.ypp_safety_score < 7.5
    assert any("YPP/YMYL" in issue for issue in res.issues)


def test_art_director_enriches_and_remotion_props_sync() -> None:
    channel = load_channel("example-data-viz")
    art = ArtDirectorAgent()
    ep = EpisodeSpec(
        episode_id="ep_test",
        channel=channel.slug,
        format="short",
        title="Test Data Story",
        graph_scenes=[
            GraphScene(
                id="s1",
                narration="In nineteen seventy a home cost two point four times annual income.",
                visual_type="hook_counter",
                headline="Housing Shift",
                points=[GraphDataPoint(label="1970", value=2.4)],
            )
        ],
    )
    enriched = art.enrich(ep, channel)
    assert enriched.graph_scenes[0].points[0].color == channel.visual.accent_color

    timings = [SceneAudioResult("s1", Path("s1.wav"), 0.0, 4.5, 4.5)]
    words = [WordTimestamp(word="In", start=0.0, end=0.2)]
    props = build_remotion_props(
        graph_scenes=enriched.graph_scenes,
        scene_timings=timings,
        words=words,
        channel=channel,
        fps=30,
        video_format="long",
        source_note="NOAA",
        audio_public_name="a.wav",
    )
    assert props["format"] == "long"
    assert props["scenes"][0]["startFrame"] == 0
    assert props["scenes"][0]["durationFrames"] == 135


def test_long_form_chapter_schema_and_publish_slots() -> None:
    ep = EpisodeSpec(
        episode_id="ep_long",
        channel="example-visual-story",
        format="long",
        title="How Cities Survive Megafloods",
        chapters=[
            ChapterSpec(
                id="ch1",
                title="Underground Cathedrals",
                scenes=[
                    VisualScene(
                        id="s1",
                        narration="Beneath Tokyo lies a cavernous concrete cathedral built to swallow typhoons.",
                        badge_label="TOKYO G-CANS",
                        image_prompt="Massive underground concrete flood pillars",
                    )
                ],
            )
        ],
    )
    assert ep.resolution == (1920, 1080)
    slots = compute_publish_slots(
        ["16:30", "23:30"],
        count=4,
        start_from=datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc),
    )
    assert slots == [
        "2026-12-03T16:30:00Z",
        "2026-12-03T23:30:00Z",
        "2026-12-04T16:30:00Z",
        "2026-12-04T23:30:00Z",
    ]


def test_human_in_the_loop_review_gate() -> None:
    channel = load_channel("example-data-viz")
    orchestrator = MultiAgentOrchestrator(llm=None)
    ep = EpisodeSpec(
        episode_id="ep_gate",
        channel=channel.slug,
        format="short",
        title="Clean Reviewed Episode",
        status="draft",
        graph_scenes=[
            GraphScene(
                id=f"s{i}",
                narration="This ocean survey changed how marine geologists map deep tectonic trenches across the entire Pacific basin.",
                visual_type="hook_counter" if i == 1 else "bar_chart",
                headline=f"Headline {i}",
                points=[GraphDataPoint(label="A", value=10.0 * i)],
            )
            for i in range(1, 7)
        ],
    )
    refined = orchestrator.refine_existing(ep, channel)
    assert refined.critique is not None and refined.critique.passed
    # Must stop at 'reviewed' and NEVER auto-approve without human sign-off
    assert refined.status == "reviewed"
    assert refined.approved_by_human is False


def test_subtitle_token_merge_and_sentence_chunking() -> None:
    from shorts_factory.workers.subtitles import group_caption_chunks, merge_split_tokens
    from shorts_factory.workers.tts import normalize_text_for_tts

    assert normalize_text_for_tts("prices for U.S. inflation") == "prices for United States inflation"
    assert normalize_text_for_tts("in the U.K. market") == "in the United Kingdom market"

    raw = [
        WordTimestamp(word="at", start=0.0, end=0.1),
        WordTimestamp(word="$59", start=0.1, end=0.3),
        WordTimestamp(word=".99", start=0.3, end=0.5),
        WordTimestamp(word="cost", start=0.5, end=0.7),
        WordTimestamp(word="30", start=0.7, end=0.9),
        WordTimestamp(word="%", start=0.9, end=1.0),
        WordTimestamp(word="to", start=1.0, end=1.1),
        WordTimestamp(word="45", start=1.1, end=1.3),
        WordTimestamp(word="%", start=1.3, end=1.4),
        WordTimestamp(word="all", start=1.4, end=1.6),
        WordTimestamp(word="-time", start=1.6, end=1.8),
        WordTimestamp(word="dollars.", start=1.8, end=2.1),
        WordTimestamp(word="Even", start=2.2, end=2.4),
        WordTimestamp(word="$201", start=2.4, end=2.6),
        WordTimestamp(word=".6", start=2.6, end=2.8),
        WordTimestamp(word="billion.", start=2.8, end=3.1),
    ]
    merged = merge_split_tokens(raw)
    words_only = [w.word for w in merged]
    assert words_only == [
        "at",
        "$59.99",
        "cost",
        "30",
        "to",
        "45%",
        "all-time",
        "dollars.",
        "Even",
        "$201.6",
        "billion.",
    ]

    chunks = group_caption_chunks(merged, max_words=5)
    chunk_texts = [" ".join(w.word for w in c) for c in chunks]
    # Sentence ending at "dollars." MUST break before "Even" starts a new caption block
    assert chunk_texts == [
        "at $59.99 cost 30",
        "to 45% all-time dollars.",
        "Even $201.6 billion.",
    ]


def test_critic_long_form_like_share_cta_reminder() -> None:
    channel = load_channel("example-data-viz")
    critic = YPPCriticAgent()

    long_without_cta = EpisodeSpec(
        episode_id="ep_long_no_cta",
        channel=channel.slug,
        format="long",
        title="Long Without CTA",
        graph_scenes=[
            GraphScene(
                id="s1",
                narration="This looked like a small shift in ocean temperature across global buoys over fifty years.",
                visual_type="hook_counter",
                headline="Ocean Shift",
                points=[GraphDataPoint(label="1970", value=20.0)],
            )
        ],
    )
    res_missing = critic.critique(long_without_cta, channel)
    assert res_missing.passed
    assert any("like-and-share CTA" in s for s in res_missing.suggestions)

    long_with_cta = EpisodeSpec(
        episode_id="ep_long_with_cta",
        channel=channel.slug,
        format="long",
        title="Long With CTA",
        graph_scenes=[
            GraphScene(
                id="s1",
                narration="Global freight costs fell ninety percent after containerization reshaped every major ocean port.",
                visual_type="hook_counter",
                headline="Freight Collapse",
                points=[GraphDataPoint(label="1956", value=5.86)],
            ),
            GraphScene(
                id="s2",
                narration="If these numbers are putting the bigger picture into focus, take a second to like this video and share it with someone who enjoys real data.",
                visual_type="chapter_title",
                headline="Chapter 02",
                points=[GraphDataPoint(label="Era", value=1970.0)],
            ),
        ],
    )
    res_present = critic.critique(long_with_cta, channel)
    assert res_present.passed
    assert not any("like-and-share CTA" in s for s in res_present.suggestions)

    short_ep = EpisodeSpec(
        episode_id="ep_short_no_cta",
        channel=channel.slug,
        format="short",
        title="Short Episode",
        graph_scenes=[
            GraphScene(
                id=f"s{i}",
                narration="This ocean survey changed how marine geologists map deep tectonic trenches across the entire Pacific basin.",
                visual_type="hook_counter" if i == 1 else "bar_chart",
                headline=f"Headline {i}",
                points=[GraphDataPoint(label="A", value=10.0 * i)],
            )
            for i in range(1, 7)
        ],
    )
    res_short = critic.critique(short_ep, channel)
    assert not any("like-and-share CTA" in s for s in res_short.suggestions)


def test_chatterbox_sentence_chunking() -> None:
    from shorts_factory.workers.chatterbox_runner import split_into_chunks

    long_scene = (
        "In nineteen thirty, economists predicted a fifteen-hour workweek by twenty thirty. "
        "They nailed the productivity forecast almost to the decimal point. "
        "Yet nearly a century later, almost nobody works three-hour shifts. "
        "Zoom out across one hundred fifty years of labor data, and the divergence jumps straight off the chart."
    )
    chunks = split_into_chunks(long_scene, max_chars=180)
    assert len(chunks) >= 2
    assert all(c.endswith(".") for c in chunks)
    assert " ".join(chunks) == long_scene


def test_scale_race_progress_era_and_funnel_metadata(tmp_path) -> None:
    from shorts_factory.agents.review_sheet import export_review_sheet

    channel = load_channel("example-data-viz")
    ep = EpisodeSpec(
        episode_id="ep_funnel_test",
        channel=channel.slug,
        format="short",
        title="Scale Race Funnel Test",
        related_episode_id="ep_039",
        pinned_comment="How many years did you guess before seeing the chart?",
        graph_scenes=[
            GraphScene(
                id="s1",
                narration="One million seconds takes eleven days while one billion takes thirty-one years.",
                visual_type="progress_era_counter",
                headline="1M vs. 1B Seconds",
                points=[
                    GraphDataPoint(label="1M Sec", value=11.5, display_value="11.5 Days"),
                    GraphDataPoint(label="1B Sec", value=11574.0, display_value="31.7 Years"),
                ],
            ),
            GraphScene(
                id="s2",
                narration="Compare how long different benchmarks take to reach one billion on a log scale.",
                visual_type="scale_race",
                headline="Log Scale Race",
                points=[
                    GraphDataPoint(label="Baseline", value=16000.0, display_value="16,000 Yrs"),
                    GraphDataPoint(label="Fast Track", value=55.0, display_value="55 Yrs"),
                ],
            ),
        ],
    )
    out_md = export_review_sheet(channel, [ep], tmp_path / "REVIEW.md")
    text = out_md.read_text(encoding="utf-8")
    assert "**Funil (Vídeo Relacionado):** `ep_039`" in text
    assert "How many years did you guess before seeing the chart?" in text
    assert "[progress_era_counter]" in text
    assert "[scale_race]" in text
