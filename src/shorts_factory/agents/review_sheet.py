from __future__ import annotations

from pathlib import Path

from shorts_factory.config import ChannelConfig
from shorts_factory.schemas.episode import EpisodeSpec


def export_review_sheet(
    channel: ChannelConfig,
    episodes: list[EpisodeSpec],
    out_md: Path,
) -> Path:
    """Generates a human-friendly Markdown review dossier with Agent Critique + full scene-by-scene scripts."""
    ref_name = Path(channel.voice.chatterbox_ref_audio).name if channel.voice.chatterbox_ref_audio else "default"
    lines: list[str] = [
        f"# Painel de Revisão Editorial — `{channel.slug}` ({channel.display_name})",
        "",
        f"- **Motor:** `{channel.engine}` | **Voz Padrão:** `chatterbox` (`{ref_name}`, exag=`{channel.voice.chatterbox_exaggeration}`, cfg=`{channel.voice.chatterbox_cfg_weight}`)",
        f"- **Total na fila:** {len(episodes)} episódios",
        "",
        "> **Como aprovar ou alterar:** Revise cada roteiro abaixo. Para aprovar em lote ou interativamente, rode:",
        f"> `uv run factory review --channel {channel.slug}`",
        f"> ou aprove IDs específicos: `uv run factory review --channel {channel.slug} --approve ep_002,ep_003`",
        "",
        "---",
        "",
    ]

    for ep in episodes:
        c = ep.critique
        score_str = f"{c.score}/10 (hook={c.hook_score}, ypp={c.ypp_safety_score}, pacing={c.pacing_score})" if c else "não auditado"
        status_badge = {
            "draft": "🟡 DRAFT",
            "reviewed": "🔵 AGUARDANDO SUA REVISÃO",
            "approved": "🟢 APROVADO P/ RENDER",
            "rejected": "🔴 REJEITADO",
            "rendered": "✅ RENDERIZADO",
            "published": "🚀 PUBLICADO",
        }.get(ep.status, ep.status)

        lines.extend(
            [
                f"## `{ep.episode_id}` — {ep.title}",
                f"- **Status:** {status_badge} | **Formato:** `{ep.format}` | **Palavras:** {ep.word_count}",
                f"- **Análise do YPP Critic Agent:** {score_str}",
                f"- **Fonte / Referência:** {ep.source_data_note or '—'}",
            ]
        )
        if ep.related_episode_id:
            lines.append(f"- **Funil (Vídeo Relacionado):** `{ep.related_episode_id}`")
        if ep.pinned_comment:
            lines.append(f"- **Comentário Fixado:** \"{ep.pinned_comment}\"")
        if ep.human_notes:
            lines.append(f"- **Notas de Revisão:** {ep.human_notes}")
        if c and c.issues:
            lines.append("- **Alertas do Agente:** " + "; ".join(c.issues))
        if c and c.suggestions:
            lines.append("- **Sugestões do Agente:** " + "; ".join(c.suggestions))

        lines.append("")
        lines.append("### Roteiro Cena a Cena")
        if ep.chapters:
            for ch_idx, ch in enumerate(ep.chapters, start=1):
                ch_words = len(ch.full_narration.split())
                lines.append(f"#### Capítulo {ch_idx}: {ch.title} (`{ch.id}` | {ch_words} palavras)")
                if ch.graph_scenes:
                    for gs in ch.graph_scenes:
                        pts = ", ".join(f"{p.label}={p.display_value or p.value}" for p in gs.points)
                        lines.append(
                            f"- **`{gs.id}` [{gs.visual_type}]** *{gs.headline}* ({pts})  \n"
                            f"  > \"{gs.narration}\""
                        )
                elif ch.scenes:
                    for sc in ch.scenes:
                        preset = f" | preset: `{sc.animation_preset}`" if sc.animation_preset else ""
                        lines.append(
                            f"- **`{sc.id}` [{sc.badge_label or sc.id}{preset}]**  \n"
                            f"  > \"{sc.narration}\""
                        )
                lines.append("")
        elif ep.graph_scenes:
            for gs in ep.graph_scenes:
                pts = ", ".join(f"{p.label}={p.display_value or p.value}" for p in gs.points)
                lines.append(
                    f"- **`{gs.id}` [{gs.visual_type}]** *{gs.headline}* ({pts})  \n"
                    f"  > \"{gs.narration}\""
                )
        elif ep.scenes:
            for sc in ep.scenes:
                preset = f" | preset: `{sc.animation_preset}`" if sc.animation_preset else ""
                lines.append(
                    f"- **`{sc.id}` [{sc.badge_label or sc.id}{preset}]**  \n"
                    f"  > \"{sc.narration}\""
                )

        lines.extend(["", "---", ""])

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")
    return out_md
