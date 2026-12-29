# Automated YouTube Publishing (`factory publish`)

`shorts-factory` can schedule rendered MP4 files directly to YouTube via the **YouTube Data API v3** using each channel's `publishing.daily_slots_utc`.

---

## 1. Install the Optional YouTube Extra

```bash
uv sync --python 3.12 --extra youtube --link-mode=copy
```

---

## 2. Configure Google Cloud Console OAuth

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a project.
2. Go to **APIs & Services → Library** and enable **YouTube Data API v3**.
   - Free default quota: **10,000 units/day** (~6 video uploads/day at 1,600 units per upload).
3. Go to **APIs & Services → OAuth consent screen**:
   - Configure the app and add your YouTube Google account.
   - Change the publishing status from **`Testing`** to **`In production`** (or refresh tokens will expire every 7 days).
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**:
   - Application type: **Desktop app**.
   - Download the JSON file and save it as:
     ```text
     credentials/client_secret_<channel_slug>.json
     ```
   *(The `credentials/` directory and `*token*.json` files are ignored by `.gitignore`.)*

---

## 3. Preview Before Uploading (`--dry-run`)

Always verify the calculated UTC schedule, titles, descriptions, and tags first:

```bash
uv run factory publish --channel <slug> --dry-run
```

---

## 4. Schedule Live Uploads (`--live`)

```bash
uv run factory publish --channel <slug> --live
```

- On the first `--live` run for a channel, a browser window opens so you can grant upload permission to the target YouTube channel. The OAuth token is cached locally in `credentials/token_<channel_slug>.json`.
- Videos are uploaded as `private` with `publishAt` set to the next available slots from `channel.yaml` (`publishing.daily_slots_utc`).
- Successfully scheduled episodes are automatically updated to `"status": "published"` in their queue JSON so they are never uploaded twice.
