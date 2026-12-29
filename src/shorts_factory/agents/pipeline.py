from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from shorts_factory.agents.llm_client import LLMClient
from shorts_factory.config import ChannelConfig
from shorts_factory.schemas.episode import (
    CritiqueResult,
    EpisodeSpec,
    VideoFormat,
)


class StrategistAgent:
    """Agent 1: Picks fresh, non-duplicate, high-retention topics grounded in channel history."""

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm

    @staticmethod
    def load_history(channel_dir: Path) -> list[str]:
        path = channel_dir / "history.json"
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("covered_topics", []))

    @staticmethod
    def record_topic(channel_dir: Path, topic_slug: str) -> None:
        path = channel_dir / "history.json"
        data = {"channel": channel_dir.name, "covered_topics": []}
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
        topics: list[str] = list(data.get("covered_topics", []))
        if topic_slug and topic_slug not in topics:
            topics.append(topic_slug)
        data["covered_topics"] = topics
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def propose_topics(
        self,
        channel: ChannelConfig,
        channel_dir: Path,
        count: int = 2,
        video_format: VideoFormat = "short",
    ) -> list[dict[str, str]]:
        if not self.llm:
            raise RuntimeError("LLM client required for automated topic generation.")
        covered = self.load_history(channel_dir)
        system_prompt = (
            "You are a senior YouTube growth strategist specializing in high-RPM Tier-1 (US/UK) "
            "faceless educational channels. Avoid clickbait lies, YMYL personal advice, and repetitive templates. "
            "Respond strictly in valid JSON."
        )
        user_prompt = (
            f"Channel: {channel.display_name}\n"
            f"Niche: {channel.niche}\n"
            f"Language: {channel.language}\n"
            f"Format: {video_format}\n"
            f"Already covered topic slugs (DO NOT REPEAT): {covered[-60:]}\n\n"
            f"Generate {count} distinct, high-curiosity topic briefs.\n"
            'Return JSON: {"topics": [{"topic_slug": "kebab-case", "working_title": "...", '
            '"hook_angle": "...", "key_facts": ["fact 1", "fact 2", "fact 3"]}]}'
        )
        raw = self.llm.generate_json(system_prompt, user_prompt, temperature=0.8)
        return list(raw.get("topics", []))[:count]


class ScriptwriterAgent:
    """Agent 2: Writes tightly-paced EpisodeSpec JSON for either Shorts (9:16) or Long-form (16:9)."""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def write_episode(
        self,
        channel: ChannelConfig,
        episode_id: str,
        topic_brief: dict[str, Any],
        video_format: VideoFormat = "short",
        feedback: CritiqueResult | None = None,
    ) -> EpisodeSpec:
        min_w, max_w = channel.editorial.short_target_words
        feedback_block = ""
        if feedback:
            feedback_block = (
                f"\nPREVIOUS DRAFT FAILED CRITIQUE (score={feedback.score}/10).\n"
                f"Issues to fix: {feedback.issues}\n"
                f"Suggestions: {feedback.suggestions}\n"
                "Rewrite cleanly fixing ALL issues.\n"
            )

        if channel.engine == "remotion_graph":
            schema_hint = (
                'Return JSON with keys: episode_id, channel, format, title, description, hashtags, '
                'topic_slug, source_data_note, related_episode_id, pinned_comment, graph_scenes: ['
                '{"id": "s1", "narration": "...", "visual_type": "hook_counter|bar_chart|line_reveal|split_vs|'
                'chapter_title|dual_line_reveal|timeline_milestones|stat_grid|scale_race|progress_era_counter", '
                '"headline": "...", "subtitle": "...", "unit": "$|%|$B|M", "highlight_label": "...", '
                '"sfx_cue": "impact|click|riser|whoosh", '
                '"points": [{"label": "...", "value": 123.4, "display_value": "$123B", "sublabel": "..."}]}]'
            )
            scene_guidance = (
                "Include 4 to 6 graph_scenes for Shorts (or 16 to 22 for 8-10 min Longs). Scene 1 MUST be "
                "visual_type='hook_counter' with a punchy opening sentence under 15 words. "
                "Use scale_race and progress_era_counter to build visual escalation. "
                "Use real, verifiable data and explain WHY the curve or ranking changes. Never produce silent charts."
            )
        else:
            schema_hint = (
                'Return JSON with keys: episode_id, channel, format, title, description, hashtags, '
                'topic_slug, source_data_note, scenes: ['
                '{"id": "s1", "narration": "...", "badge_label": "SHORT TECH LABEL", '
                '"image_prompt": "detailed visual subject description", '
                '"camera_motion": "zoom_in|zoom_out|pan_left|pan_right", "sfx_cue": "whoosh|impact|riser|click"}]'
            )
            scene_guidance = (
                "Include 8 to 11 visual scenes (roughly 1 scene every 4-5 seconds). "
                "Scene 1 MUST open with a concrete engineering paradox or visual surprise in the first 2 seconds."
            )

        length_rule = (
            f"Total narration MUST be between {min_w} and {max_w} words (~28-42 seconds). "
            "Do NOT include a like/share CTA in Shorts. Include a concise pinned_comment."
            if video_format == "short"
            else (
                "Target 8-10 minutes total (~1,200-1,450 words) structured in escalating levels/chapters. "
                "Include EXACTLY ONE natural, non-cliché call-to-action during a mid-video scene/chapter break "
                "(never in the opening hook, never 'smash that like') briefly asking the viewer to like, "
                "subscribe with the notification bell on, and share the video. Include a concise pinned_comment."
            )
        )

        system_prompt = (
            "You are an elite documentary scriptwriter for YouTube. Never use filler openings like "
            f"{channel.editorial.forbidden_patterns}. Write crisp, spoken, visual-first prose. "
            "Respond strictly in valid JSON."
        )
        user_prompt = (
            f"Episode ID: {episode_id}\n"
            f"Channel slug: {channel.slug}\n"
            f"Format: {video_format}\n"
            f"Topic brief: {json.dumps(topic_brief)}\n"
            f"{length_rule}\n"
            f"{scene_guidance}\n"
            f"{feedback_block}\n"
            f"{schema_hint}"
        )
        raw = self.llm.generate_json(system_prompt, user_prompt, temperature=0.65)
        raw["episode_id"] = episode_id
        raw["channel"] = channel.slug
        raw["format"] = video_format
        return EpisodeSpec.model_validate(raw)


class YPPCriticAgent:
    """Agent 3: Audits episodes for retention, pacing, and YouTube Inauthentic Content safety."""

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm

    def critique(self, episode: EpisodeSpec, channel: ChannelConfig) -> CritiqueResult:
        issues: list[str] = []
        suggestions: list[str] = []

        narration = episode.full_narration.strip()
        lower_narration = narration.lower()
        word_count = episode.word_count

        hook_score = 9.0
        ypp_safety_score = 9.5
        pacing_score = 9.0

        # 1. Forbidden cliché check
        for phrase in channel.editorial.forbidden_patterns:
            if phrase.lower() in lower_narration[:180]:
                issues.append(f"Weak cliché opening detected: '{phrase}'.")
                suggestions.append("Start immediately with a sharp paradox, number, or visual action.")
                hook_score -= 2.5

        # 2. First sentence length (0-2s hook punchiness)
        first_sentence = re.split(r"[.!?]", narration)[0].strip()
        if len(first_sentence.split()) > 18:
            issues.append(f"Opening hook sentence too long ({len(first_sentence.split())} words).")
            suggestions.append("Keep the first sentence under 15 words so it lands within 2.5 seconds.")
            hook_score -= 1.5

        # 3. Word count & pacing check for Shorts
        if episode.format == "short":
            min_w, max_w = channel.editorial.short_target_words
            if word_count < min_w - 15:
                issues.append(f"Script too short ({word_count} words; target {min_w}-{max_w}).")
                pacing_score -= 2.0
            elif word_count > max_w + 25:
                issues.append(f"Script too long for punchy Short ({word_count} words; target {min_w}-{max_w}).")
                pacing_score -= 1.5

            scene_count = len(episode.scenes) if episode.scenes else len(episode.graph_scenes)
            min_scenes = 4 if channel.engine == "remotion_graph" else 6
            if scene_count < min_scenes:
                issues.append(f"Too few visual changes ({scene_count} scenes; minimum {min_scenes}).")
                suggestions.append("Increase visual pacing so the screen evolves every 4-8 seconds.")
                pacing_score -= 2.0
                ypp_safety_score -= 1.5

        # 4. YPP Inauthentic / YMYL red-flag scan
        ymyl_flags = [
            "buy this stock",
            "guaranteed profit",
            "cure your",
            "medical advice",
            "subscribe and comment amen",
        ]
        for flag in ymyl_flags:
            if flag in lower_narration:
                issues.append(f"YPP/YMYL compliance risk phrase detected: '{flag}'.")
                ypp_safety_score -= 4.0

        # 5. Graph data sanity check (avoid silent/empty graphs)
        all_graph_scenes = list(episode.graph_scenes)
        for ch in episode.chapters:
            all_graph_scenes.extend(ch.graph_scenes)
        if all_graph_scenes:
            for gs in all_graph_scenes:
                if len(gs.narration.split()) < 6:
                    issues.append(f"Graph scene '{gs.id}' has minimal narration (risk of repetitive chart flag).")
                    ypp_safety_score -= 1.5

        # 6. Visual prompt uniqueness check
        all_visual_scenes = list(episode.scenes)
        for ch in episode.chapters:
            all_visual_scenes.extend(ch.scenes)
        if all_visual_scenes:
            prompts = [s.image_prompt.strip().lower() for s in all_visual_scenes]
            if len(set(prompts)) < len(prompts):
                issues.append("Duplicate image_prompt found across scenes.")
                suggestions.append("Give every scene a distinct camera angle or cutaway detail.")
                ypp_safety_score -= 2.0

        # 7. Long-form mid-video Like & Share CTA reminder (long videos only)
        if episode.format == "long":
            has_like_cta = bool(
                re.search(
                    r"\b(like|liking)\s+(this|the)\s+(video|episode)\b"
                    r"|\b(give|leave|drop|hit)\s+(it|this(\s+video)?|the)?\s*a?\s*like\b",
                    lower_narration,
                )
            )
            has_share_cta = bool(
                re.search(
                    r"\b(share|sharing)\s+(it|this(\s+(video|episode))?)\b",
                    lower_narration,
                )
            )
            if not (has_like_cta and has_share_cta):
                suggestions.append(
                    "Long-form Style Bible reminder: add 1 brief, natural like-and-share CTA "
                    "during a mid-video scene/chapter break (long videos only)."
                )

        hook_score = max(0.0, min(10.0, hook_score))
        ypp_safety_score = max(0.0, min(10.0, ypp_safety_score))
        pacing_score = max(0.0, min(10.0, pacing_score))
        overall = round((hook_score * 0.35 + ypp_safety_score * 0.40 + pacing_score * 0.25), 2)

        passed = overall >= 8.0 and ypp_safety_score >= 7.5 and not any("YPP/YMYL" in i for i in issues)
        return CritiqueResult(
            passed=passed,
            score=overall,
            hook_score=round(hook_score, 2),
            ypp_safety_score=round(ypp_safety_score, 2),
            pacing_score=round(pacing_score, 2),
            word_count=word_count,
            issues=issues,
            suggestions=suggestions,
        )


class ArtDirectorAgent:
    """Agent 4: Locks channel visual identity onto scene prompts or validates Remotion graph palettes."""

    def enrich(self, episode: EpisodeSpec, channel: ChannelConfig) -> EpisodeSpec:
        aspect_hint = "vertical 9:16 composition" if episode.format == "short" else "widescreen 16:9 composition"
        style = channel.visual.style_guide.strip()

        def _enrich_visual_scenes(scenes: list[Any]) -> None:
            motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
            for idx, scene in enumerate(scenes):
                if style and style[:28].lower() not in scene.image_prompt.lower():
                    scene.image_prompt = f"{scene.image_prompt.rstrip('.')}. {style}, {aspect_hint}."
                if not scene.camera_motion:
                    scene.camera_motion = motions[idx % len(motions)]

        def _enrich_graph_scenes(graph_scenes: list[Any]) -> None:
            palette = [
                channel.visual.accent_color,
                channel.visual.secondary_color,
                "#38BDF8",
                "#A855F7",
                channel.visual.danger_color,
            ]
            for gs in graph_scenes:
                for idx, pt in enumerate(gs.points):
                    if not pt.color:
                        pt.color = palette[idx % len(palette)]

        if episode.scenes:
            _enrich_visual_scenes(episode.scenes)
        if episode.graph_scenes:
            _enrich_graph_scenes(episode.graph_scenes)
        for chapter in episode.chapters:
            if chapter.scenes:
                _enrich_visual_scenes(chapter.scenes)
            if chapter.graph_scenes:
                _enrich_graph_scenes(chapter.graph_scenes)

        return episode


class MultiAgentOrchestrator:
    """Coordinates Agents 1-4 with an automatic rewrite loop when the YPP Critic rejects a draft."""

    def __init__(self, llm: LLMClient | None = None, max_rewrites: int = 2) -> None:
        self.strategist = StrategistAgent(llm)
        self.scriptwriter = ScriptwriterAgent(llm) if llm else None
        self.critic = YPPCriticAgent(llm)
        self.art_director = ArtDirectorAgent()
        self.max_rewrites = max_rewrites

    def refine_existing(self, episode: EpisodeSpec, channel: ChannelConfig) -> EpisodeSpec:
        """Runs Critic + Art Director on queued episodes and places them in 'reviewed' for human approval."""
        enriched = self.art_director.enrich(episode, channel)
        critique = self.critic.critique(enriched, channel)
        enriched.critique = critique
        if enriched.status in ("draft", "reviewed"):
            enriched.status = "reviewed" if critique.passed else "draft"
        return enriched

    def generate_batch(
        self,
        channel: ChannelConfig,
        channel_dir: Path,
        count: int = 2,
        video_format: VideoFormat = "short",
    ) -> list[EpisodeSpec]:
        if not self.scriptwriter:
            raise RuntimeError("Active LLM provider required for generate_batch.")
        topics = self.strategist.propose_topics(channel, channel_dir, count=count, video_format=video_format)
        queue_dir = channel_dir / "queue"
        queue_dir.mkdir(parents=True, exist_ok=True)
        existing_count = len(list(queue_dir.glob("*.json")))

        results: list[EpisodeSpec] = []
        for idx, brief in enumerate(topics, start=1):
            ep_id = f"ep_{existing_count + idx:03d}"
            feedback: CritiqueResult | None = None
            episode: EpisodeSpec | None = None
            for _attempt in range(self.max_rewrites + 1):
                episode = self.scriptwriter.write_episode(
                    channel=channel,
                    episode_id=ep_id,
                    topic_brief=brief,
                    video_format=video_format,
                    feedback=feedback,
                )
                episode = self.art_director.enrich(episode, channel)
                feedback = self.critic.critique(episode, channel)
                episode.critique = feedback
                if feedback.passed:
                    episode.status = "reviewed"
                    break
            assert episode is not None
            episode.approved_by_human = False
            out_path = queue_dir / f"{ep_id}.json"
            out_path.write_text(episode.model_dump_json(indent=2), encoding="utf-8")
            self.strategist.record_topic(channel_dir, episode.topic_slug or brief.get("topic_slug", ep_id))
            results.append(episode)
        return results
