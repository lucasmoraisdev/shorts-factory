from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from shorts_factory.config import ChannelConfig
from shorts_factory.schemas.episode import EpisodeSpec

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def compute_publish_slots(
    daily_slots_utc: list[str],
    count: int,
    start_from: datetime | None = None,
) -> list[str]:
    """Generates future ISO-8601 UTC publishAt timestamps matching daily channel slots (e.g. 2/day)."""
    now = (start_from or datetime.now(timezone.utc)) + timedelta(minutes=20)
    slots: list[str] = []
    day_offset = 0
    while len(slots) < count:
        day = (now + timedelta(days=day_offset)).date()
        for hhmm in sorted(daily_slots_utc):
            h, m = (int(x) for x in hhmm.split(":"))
            candidate = datetime(day.year, day.month, day.day, h, m, tzinfo=timezone.utc)
            if candidate > now:
                slots.append(candidate.strftime("%Y-%m-%dT%H:%M:%SZ"))
                if len(slots) >= count:
                    break
        day_offset += 1
    return slots


class YouTubePublisher:
    """Schedules Shorts & Long-form uploads via YouTube Data API v3 (1,600 units/upload; 6/day free)."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def _get_service(self, channel_slug: str):
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise RuntimeError(
                "YouTube dependencies not installed. Run: uv sync --extra youtube"
            ) from exc

        creds_dir = self.repo_root / "credentials"
        creds_dir.mkdir(parents=True, exist_ok=True)
        client_secret = creds_dir / f"client_secret_{channel_slug}.json"
        if not client_secret.exists():
            client_secret = creds_dir / "client_secret.json"
        if not client_secret.exists():
            raise FileNotFoundError(
                f"Missing Google OAuth client secret at {client_secret}. "
                "Download OAuth Desktop JSON from Google Cloud Console and set app to 'In production'."
            )

        token_path = creds_dir / f"token_{channel_slug}.json"
        creds = None
        if token_path.exists():
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
                creds = flow.run_local_server(port=0)
            token_path.write_text(creds.to_json(), encoding="utf-8")

        return build("youtube", "v3", credentials=creds)

    def upload_episode(
        self,
        episode: EpisodeSpec,
        video_path: Path,
        channel: ChannelConfig,
        publish_at_utc: str | None = None,
        dry_run: bool = False,
    ) -> dict:
        hashtags = list(dict.fromkeys([*episode.hashtags, *channel.publishing.default_hashtags]))
        if episode.format == "short" and "#Shorts" not in hashtags:
            hashtags.append("#Shorts")

        desc_parts = [episode.description.strip()]
        if episode.source_data_note:
            note = episode.source_data_note.strip()
            if note.lower().startswith(("source:", "sources:", "data / sources:")):
                desc_parts.append(note)
            else:
                desc_parts.append(f"Data / Sources: {note}")
        desc_parts.append(" ".join(hashtags))
        description = "\n\n".join(p for p in desc_parts if p)

        body = {
            "snippet": {
                "title": episode.title[:100],
                "description": description,
                "categoryId": channel.publishing.category_id,
                "defaultLanguage": channel.language,
            },
            "status": {
                "privacyStatus": "private" if publish_at_utc else "public",
                "selfDeclaredMadeForKids": channel.publishing.made_for_kids,
                "containsSyntheticMedia": channel.editorial.contains_synthetic_media,
            },
        }
        if publish_at_utc:
            body["status"]["publishAt"] = publish_at_utc

        if dry_run:
            return {"dry_run": True, "video_path": str(video_path), "payload": body}

        from googleapiclient.http import MediaFileUpload

        youtube = self._get_service(channel.slug)
        media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = request.execute()
        return response
