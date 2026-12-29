from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from shorts_factory.agents import LLMClient, MultiAgentOrchestrator
from shorts_factory.agents.review_sheet import export_review_sheet
from shorts_factory.config import (
    ChannelConfig,
    ProfileConfig,
    find_repo_root,
    list_channels,
    load_channel,
    load_profile,
)
from shorts_factory.publisher import YouTubePublisher, compute_publish_slots
from shorts_factory.schemas.episode import EpisodeSpec, VideoFormat
from shorts_factory.workers import (
    ImageWorker,
    SubtitleWorker,
    TTSWorker,
    render_cartoon_episode,
    render_remotion_episode,
    render_visual_episode,
)
from shorts_factory.workers.compiler_long import compile_shorts_to_long_16x9, concat_chapter_videos

app = typer.Typer(help="shorts-factory: Git-first multi-agent YouTube Shorts & Long-form factory.")
console = Console()


def _init_env() -> Path:
    root = find_repo_root()
    load_dotenv(root / ".env")
    return root


def _load_queue_episodes(channel_dir: Path, episode_id: str | None = None) -> list[tuple[Path, EpisodeSpec]]:
    queue_dir = channel_dir / "queue"
    if not queue_dir.exists():
        return []
    files = [queue_dir / f"{episode_id}.json"] if episode_id else sorted(queue_dir.glob("*.json"))
    loaded: list[tuple[Path, EpisodeSpec]] = []
    for f in files:
        if f.exists():
            loaded.append((f, EpisodeSpec.model_validate_json(f.read_text(encoding="utf-8"))))
    return loaded


def _build_single_episode(
    episode: EpisodeSpec,
    channel: ChannelConfig,
    profile: ProfileConfig,
    repo_root: Path,
) -> Path:
    tts = TTSWorker(profile, repo_root)
    subs = SubtitleWorker(profile)
    images = ImageWorker(profile, repo_root)

    work_dir = repo_root / "work" / channel.slug / episode.episode_id
    out_dir = repo_root / "output" / channel.slug
    work_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / f"{episode.episode_id}_{episode.format}.mp4"

    # Native multi-chapter Long-form (20-40 min documentaries rendered chapter-by-chapter)
    if episode.format == "long" and episode.chapters:
        chapter_outputs: list[tuple[str, Path]] = []
        for idx, chapter in enumerate(episode.chapters, start=1):
            ch_work = work_dir / f"ch_{idx:02d}"
            ch_out = ch_work / f"ch_{idx:02d}.mp4"
            if ch_out.exists():
                chapter_outputs.append((chapter.title, ch_out))
                continue
            console.print(f"  [cyan]Chapter {idx}/{len(episode.chapters)}:[/cyan] {chapter.title}")
            if channel.engine == "remotion_graph":
                scene_pairs = [(s.id, s.narration) for s in chapter.graph_scenes]
                audio_res = tts.synthesize_scenes(scene_pairs, channel, ch_work)
                words = subs.transcribe_words(audio_res.combined_wav, channel.language)
                render_remotion_episode(
                    graph_scenes=chapter.graph_scenes,
                    scene_timings=audio_res.scene_timings,
                    words=words,
                    narration_wav=audio_res.combined_wav,
                    channel=channel,
                    profile=profile,
                    repo_root=repo_root,
                    work_dir=ch_work,
                    out_mp4=ch_out,
                    video_format="long",
                    source_note=episode.source_data_note,
                )
            else:
                scene_pairs = [(s.id, s.narration) for s in chapter.scenes]
                audio_res = tts.synthesize_scenes(scene_pairs, channel, ch_work)
                words = subs.transcribe_words(audio_res.combined_wav, channel.language)
                ass_path = subs.write_ass_captions(words, ch_work / "captions.ass", channel, video_format="long")
                scene_imgs = [
                    images.resolve_scene_image(s, channel, episode.episode_id, ch_work, video_format="long")
                    for s in chapter.scenes
                ]
                render_visual_episode(
                    scenes=chapter.scenes,
                    scene_images=scene_imgs,
                    scene_timings=audio_res.scene_timings,
                    narration_wav=audio_res.combined_wav,
                    ass_path=ass_path,
                    channel=channel,
                    profile=profile,
                    repo_root=repo_root,
                    work_dir=ch_work,
                    out_mp4=ch_out,
                    video_format="long",
                )
            chapter_outputs.append((chapter.title, ch_out))
        final_mp4, _chapters_txt = concat_chapter_videos(chapter_outputs, out_mp4, work_dir)
        return final_mp4

    # Standard Short (9:16) or single-block Long (16:9)
    if channel.engine == "remotion_graph":
        scene_pairs = [(s.id, s.narration) for s in episode.graph_scenes]
        console.print(f"  [cyan]1/3 TTS ({profile.tts.provider}):[/cyan] {len(scene_pairs)} graph scenes...")
        audio_res = tts.synthesize_scenes(scene_pairs, channel, work_dir)

        console.print("  [cyan]2/3 Subtitles (Faster-Whisper):[/cyan] aligning word timestamps...")
        words = subs.transcribe_words(audio_res.combined_wav, channel.language)
        subs.save_words_json(words, work_dir / "words.json")

        console.print(f"  [cyan]3/3 Rendering Remotion ({episode.format}):[/cyan] {out_mp4.name}...")
        return render_remotion_episode(
            graph_scenes=episode.graph_scenes,
            scene_timings=audio_res.scene_timings,
            words=words,
            narration_wav=audio_res.combined_wav,
            channel=channel,
            profile=profile,
            repo_root=repo_root,
            work_dir=work_dir,
            out_mp4=out_mp4,
            video_format=episode.format,
            source_note=episode.source_data_note,
        )

    if channel.engine == "remotion_cartoon":
        scene_pairs = [(s.id, s.narration) for s in episode.scenes]
        console.print(f"  [cyan]1/3 TTS ({profile.tts.provider}):[/cyan] {len(scene_pairs)} cartoon scenes...")
        audio_res = tts.synthesize_scenes(scene_pairs, channel, work_dir)

        console.print("  [cyan]2/3 Subtitles (Faster-Whisper):[/cyan] aligning word timestamps...")
        words = subs.transcribe_words(audio_res.combined_wav, channel.language)
        subs.save_words_json(words, work_dir / "words.json")

        console.print(f"  [cyan]3/3 Rendering 2D Cartoon ({episode.format}):[/cyan] {out_mp4.name}...")
        return render_cartoon_episode(
            scenes=episode.scenes,
            scene_timings=audio_res.scene_timings,
            words=words,
            narration_wav=audio_res.combined_wav,
            channel=channel,
            profile=profile,
            repo_root=repo_root,
            work_dir=work_dir,
            out_mp4=out_mp4,
            video_format=episode.format,
        )

    scene_pairs = [(s.id, s.narration) for s in episode.scenes]
    console.print(f"  [cyan]1/4 TTS ({profile.tts.provider}):[/cyan] {len(scene_pairs)} visual scenes...")
    audio_res = tts.synthesize_scenes(scene_pairs, channel, work_dir)

    console.print("  [cyan]2/4 Subtitles (Faster-Whisper):[/cyan] building viral .ASS captions...")
    words = subs.transcribe_words(audio_res.combined_wav, channel.language)
    subs.save_words_json(words, work_dir / "words.json")
    ass_path = subs.write_ass_captions(words, work_dir / "captions.ass", channel, video_format=episode.format)

    console.print(f"  [cyan]3/4 Visuals ({profile.images.provider}):[/cyan] resolving {len(episode.scenes)} frames...")
    scene_imgs = [
        images.resolve_scene_image(s, channel, episode.episode_id, work_dir, video_format=episode.format)
        for s in episode.scenes
    ]

    console.print(f"  [cyan]4/4 Rendering FFmpeg ({profile.render.video_codec}):[/cyan] {out_mp4.name}...")
    return render_visual_episode(
        scenes=episode.scenes,
        scene_images=scene_imgs,
        scene_timings=audio_res.scene_timings,
        narration_wav=audio_res.combined_wav,
        ass_path=ass_path,
        channel=channel,
        profile=profile,
        repo_root=repo_root,
        work_dir=work_dir,
        out_mp4=out_mp4,
        video_format=episode.format,
    )


@app.command()
def status() -> None:
    """Shows all configured channels, review status breakdown, and rendered videos."""
    root = _init_env()
    table = Table(title="shorts-factory Status")
    table.add_column("Channel", style="bold cyan")
    table.add_column("Engine")
    table.add_column("Waiting Review", justify="right")
    table.add_column("Approved", justify="right", style="green")
    table.add_column("Rendered MP4s", justify="right", style="magenta")
    for slug in list_channels(root):
        ch = load_channel(slug, root)
        items = _load_queue_episodes(root / "channels" / slug)
        waiting = sum(1 for _, e in items if e.status in ("draft", "reviewed"))
        approved = sum(1 for _, e in items if e.status == "approved")
        out_dir = root / "output" / slug
        r_count = len(list(out_dir.glob("*.mp4"))) if out_dir.exists() else 0
        table.add_row(slug, ch.engine, str(waiting), str(approved), str(r_count))
    console.print(table)


@app.command()
def plan(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel slug"),
    count: int = typer.Option(2, "--count", "-n", help="Number of episodes to generate"),
    profile: str = typer.Option("workstation-gpu", "--profile", "-p", help="Profile name (ollama/gemini/openai)"),
    video_format: VideoFormat = typer.Option("short", "--format", "-f", help="short or long"),
) -> None:
    """Runs Agents 1-4 (Strategist -> Scriptwriter -> YPP Critic -> Art Director) and exports REVIEW_BATCH.md."""
    root = _init_env()
    ch_cfg = load_channel(channel, root)
    prof_cfg = load_profile(profile, root)
    llm = LLMClient(prof_cfg.llm)
    orchestrator = MultiAgentOrchestrator(llm=llm)
    ch_dir = root / "channels" / channel
    episodes = orchestrator.generate_batch(ch_cfg, ch_dir, count=count, video_format=video_format)
    for ep in episodes:
        score = ep.critique.score if ep.critique else 0.0
        console.print(f"[cyan]Ready for human review[/cyan] {ep.episode_id} | score={score}/10 | {ep.title}")
    all_eps = [ep for _, ep in _load_queue_episodes(ch_dir)]
    sheet = export_review_sheet(ch_cfg, all_eps, ch_dir / "REVIEW_BATCH.md")
    console.print(f"[bold green]Review sheet exported:[/bold green] {sheet}")


@app.command()
def critique(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel slug"),
    episode: Optional[str] = typer.Option(None, "--episode", "-e", help="Specific episode ID"),
) -> None:
    """Runs YPP Critic + Art Director offline ($0) and exports REVIEW_BATCH.md for human approval."""
    root = _init_env()
    ch_cfg = load_channel(channel, root)
    ch_dir = root / "channels" / channel
    orchestrator = MultiAgentOrchestrator(llm=None)
    items = _load_queue_episodes(ch_dir, episode)
    if not items:
        console.print("[yellow]No queued episodes found.[/yellow]")
        return
    for path, ep in items:
        updated = orchestrator.refine_existing(ep, ch_cfg)
        path.write_text(updated.model_dump_json(indent=2), encoding="utf-8")
        c = updated.critique
        assert c is not None
        badge = "[green]PASS[/green]" if c.passed else "[red]NEEDS FIX[/red]"
        console.print(
            f"{badge} {updated.episode_id} [{updated.status}] | score={c.score}/10 "
            f"(hook={c.hook_score}, ypp={c.ypp_safety_score}, pacing={c.pacing_score}, words={c.word_count})"
        )
        for issue in c.issues:
            console.print(f"   [red]- {issue}[/red]")
    all_eps = [ep for _, ep in _load_queue_episodes(ch_dir)]
    sheet = export_review_sheet(ch_cfg, all_eps, ch_dir / "REVIEW_BATCH.md")
    console.print(f"\n[bold cyan]Review dossier updated:[/bold cyan] {sheet}")


@app.command()
def review(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel slug"),
    approve: Optional[str] = typer.Option(None, "--approve", help="Comma-separated episode IDs to approve"),
    reject: Optional[str] = typer.Option(None, "--reject", help="Comma-separated episode IDs to reject"),
    approve_all: bool = typer.Option(False, "--approve-all", help="Approve all 'reviewed' episodes in queue"),
    note: Optional[str] = typer.Option(None, "--note", help="Attach a human review note to affected episodes"),
) -> None:
    """Human-in-the-Loop editorial review gate: inspect, edit, approve, or reject scripts before rendering."""
    root = _init_env()
    ch_cfg = load_channel(channel, root)
    ch_dir = root / "channels" / channel
    items = _load_queue_episodes(ch_dir)
    if not items:
        console.print("[yellow]No episodes in queue.[/yellow]")
        return

    approve_set = {x.strip() for x in (approve or "").split(",") if x.strip()}
    reject_set = {x.strip() for x in (reject or "").split(",") if x.strip()}
    batch_mode = bool(approve_set or reject_set or approve_all)

    for path, ep in items:
        if batch_mode:
            if ep.episode_id in reject_set:
                ep.status = "rejected"
                ep.approved_by_human = False
                if note:
                    ep.human_notes = note
                path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
                console.print(f"[red]REJECTED[/red] {ep.episode_id} — {ep.title}")
            elif ep.episode_id in approve_set or (approve_all and ep.status == "reviewed"):
                ep.status = "approved"
                ep.approved_by_human = True
                if note:
                    ep.human_notes = note
                path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
                console.print(f"[green]APPROVED[/green] {ep.episode_id} — {ep.title}")
            continue

        # Interactive mode: walk through episodes awaiting decision
        if ep.status not in ("draft", "reviewed"):
            continue
        c = ep.critique
        console.print(f"\n[bold magenta]=== {ep.episode_id}: {ep.title} ===[/bold magenta]")
        if c:
            console.print(
                f"Agent Critique: [bold]{c.score}/10[/bold] "
                f"(hook={c.hook_score}, ypp={c.ypp_safety_score}, pacing={c.pacing_score}, words={c.word_count})"
            )
            for issue in c.issues:
                console.print(f"  [yellow]! {issue}[/yellow]")
        if ep.chapters:
            for ch_idx, ch in enumerate(ep.chapters, start=1):
                console.print(f"  [bold yellow]Chapter {ch_idx}: {ch.title}[/bold yellow]")
                for gs in ch.graph_scenes:
                    console.print(f"    [cyan]{gs.id}[/cyan] ({gs.visual_type} — {gs.headline}): {gs.narration}")
                for sc in ch.scenes:
                    console.print(f"    [cyan]{sc.id}[/cyan] ({sc.badge_label}): {sc.narration}")
        elif ep.graph_scenes:
            for gs in ep.graph_scenes:
                console.print(f"  [cyan]{gs.id}[/cyan] ({gs.visual_type} — {gs.headline}): {gs.narration}")
        else:
            for sc in ep.scenes:
                console.print(f"  [cyan]{sc.id}[/cyan] ({sc.badge_label}): {sc.narration}")

        action = typer.prompt("Action [a=approve / e=edit title / r=reject / s=skip / q=quit]", default="s").strip().lower()
        if action == "q":
            break
        if action == "e":
            new_title = typer.prompt("New title", default=ep.title)
            ep.title = new_title
            human_note = typer.prompt("Note (optional)", default=ep.human_notes)
            ep.human_notes = human_note
            if typer.confirm("Approve this edited episode now?", default=True):
                ep.status = "approved"
                ep.approved_by_human = True
            path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
            console.print(f"[green]UPDATED[/green] {ep.episode_id} -> {ep.status}")
        elif action == "a":
            ep.status = "approved"
            ep.approved_by_human = True
            path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
            console.print(f"[green]APPROVED[/green] {ep.episode_id}")
        elif action == "r":
            ep.status = "rejected"
            ep.approved_by_human = False
            ep.human_notes = typer.prompt("Rejection reason (optional)", default="")
            path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
            console.print(f"[red]REJECTED[/red] {ep.episode_id}")

    all_eps = [ep for _, ep in _load_queue_episodes(ch_dir)]
    sheet = export_review_sheet(ch_cfg, all_eps, ch_dir / "REVIEW_BATCH.md")
    console.print(f"\n[cyan]Updated review dossier:[/cyan] {sheet}")


@app.command()
def build(
    channel: Optional[str] = typer.Option(None, "--channel", "-c", help="Channel slug (omit with --all)"),
    all_channels: bool = typer.Option(False, "--all", help="Build approved episodes for all channels"),
    episode: Optional[str] = typer.Option(None, "--episode", "-e", help="Specific episode ID"),
    profile: str = typer.Option("laptop-4gb", "--profile", "-p", help="Hardware profile"),
    force: bool = typer.Option(False, "--force", help="Bypass human approval gate (for quick tests)"),
) -> None:
    """Builds audio, subtitles, visuals, and final MP4(s) ONLY for human-approved episodes."""
    root = _init_env()
    prof_cfg = load_profile(profile, root)
    slugs = list_channels(root) if all_channels else ([channel] if channel else [])
    if not slugs:
        raise typer.BadParameter("Pass --channel <slug> or --all.")

    orchestrator = MultiAgentOrchestrator(llm=None)
    for slug in slugs:
        ch_cfg = load_channel(slug, root)
        ch_dir = root / "channels" / slug
        items = _load_queue_episodes(ch_dir, episode)
        if not items:
            console.print(f"[yellow]{slug}: no episodes in queue.[/yellow]")
            continue
        for path, ep in items:
            if not force and ep.status != "approved":
                console.print(
                    f"[yellow]Skipping {slug}/{ep.episode_id}[/yellow] (status={ep.status}) — "
                    f"approve first with: uv run factory review --channel {slug} --approve {ep.episode_id}"
                )
                continue
            ep = orchestrator.refine_existing(ep, ch_cfg)
            console.print(f"\n[bold magenta]Building {slug}/{ep.episode_id}[/bold magenta] — {ep.title}")
            out_mp4 = _build_single_episode(ep, ch_cfg, prof_cfg, root)
            ep.status = "rendered"
            path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
            console.print(f"[bold green]DONE:[/bold green] {out_mp4}")


@app.command("compile-weekly")
def compile_weekly(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel slug"),
    profile: str = typer.Option("laptop-4gb", "--profile", "-p", help="Hardware profile"),
    name: str = typer.Option("weekly_compilation_01", "--name", help="Output compilation filename"),
) -> None:
    """Compiles rendered Shorts into a 16:9 widescreen long-form video with chapters."""
    root = _init_env()
    ch_cfg = load_channel(channel, root)
    prof_cfg = load_profile(profile, root)
    out_dir = root / "output" / channel
    mp4s = sorted(p for p in out_dir.glob("*_short.mp4")) if out_dir.exists() else []
    if not mp4s:
        console.print("[yellow]No rendered *_short.mp4 files found to compile.[/yellow]")
        return

    queue_map = {
        ep.episode_id: ep.title for _, ep in _load_queue_episodes(root / "channels" / channel)
    }
    pairs = []
    for p in mp4s:
        ep_id = p.stem.replace("_short", "")
        pairs.append((queue_map.get(ep_id, ep_id), p))

    out_mp4 = out_dir / f"{name}_long.mp4"
    work_dir = root / "work" / channel / name
    final_mp4, chapters_txt = compile_shorts_to_long_16x9(pairs, ch_cfg, prof_cfg, work_dir, out_mp4)
    console.print(f"[bold green]Compiled 16:9 Long-Form:[/bold green] {final_mp4}")
    console.print(f"[cyan]Chapters file:[/cyan] {chapters_txt}")


@app.command()
def publish(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel slug"),
    episode: Optional[str] = typer.Option(None, "--episode", "-e", help="Specific episode ID"),
    dry_run: bool = typer.Option(True, "--dry-run/--live", help="Preview schedule without uploading"),
) -> None:
    """Schedules rendered MP4s 2x/day via YouTube Data API v3."""
    root = _init_env()
    ch_cfg = load_channel(channel, root)
    items = _load_queue_episodes(root / "channels" / channel, episode)
    ready: list[tuple[Path, EpisodeSpec, Path]] = []
    for path, ep in items:
        mp4 = root / "output" / channel / f"{ep.episode_id}_{ep.format}.mp4"
        if mp4.exists() and ep.status != "published":
            ready.append((path, ep, mp4))

    if not ready:
        console.print("[yellow]No rendered unpublished MP4s ready.[/yellow]")
        return

    slots = compute_publish_slots(ch_cfg.publishing.daily_slots_utc, count=len(ready))
    publisher = YouTubePublisher(root)

    for (path, ep, mp4), slot in zip(ready, slots):
        res = publisher.upload_episode(ep, mp4, ch_cfg, publish_at_utc=slot, dry_run=dry_run)
        if dry_run:
            console.print(f"[cyan][DRY RUN][/cyan] {ep.episode_id} -> {slot} | {ep.title}")
            console.print_json(json.dumps(res["payload"]))
        else:
            ep.status = "published"
            path.write_text(ep.model_dump_json(indent=2), encoding="utf-8")
            console.print(f"[bold green]SCHEDULED[/bold green] {ep.episode_id} -> {slot} | videoId={res.get('id')}")


if __name__ == "__main__":
    app()
