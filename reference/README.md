# YouTube Upload Agent

Python CLI that uploads a local video file to YouTube via the Data API v3
(OAuth 2.0 installed-app flow, resumable upload). Portable — no hardcoded
project paths.

## Layout

- Script + venv: wherever you placed this folder (typically
  `~/.claude/skills/youtube-upload/reference/`).
- OAuth credentials: `~/.config/youtube-upload/` (or override via
  `--client-secret` / `--token`, or env vars `YT_CLIENT_SECRET` / `YT_TOKEN`).

## One-time setup

1. Google Cloud Console → enable **YouTube Data API v3**.
2. Credentials → Create OAuth client ID → **Desktop app** → Download JSON.
3. OAuth consent screen → add your Google account as a **Test user**.
4. Stage the credentials:
   ```sh
   mkdir -p ~/.config/youtube-upload
   mv ~/Downloads/client_secret*.json ~/.config/youtube-upload/client_secret.json
   ```
5. Install deps next to the script:
   ```sh
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

## Use

```sh
.venv/bin/python upload.py path/to/video.mp4
.venv/bin/python upload.py video.mp4 --title "My talk" --privacy unlisted
.venv/bin/python upload.py video.mp4 --tags "demo,test" --description "Hello"
```

First run opens a browser to authorize; the token is cached to
`~/.config/youtube-upload/token.pickle` so subsequent runs are non-interactive.

## Notes

- Default privacy is `public` — change with `--privacy unlisted|private`.
- Resumable upload with retries on 5xx; safe to re-run if the network dies.
- Quota: a single upload costs ~1600 units of your daily 10,000-unit quota.
