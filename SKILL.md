---
name: youtube-upload
description: Upload a local video file to YouTube. Use when the user asks to upload, publish, post, or push a video to YouTube — e.g. "upload ~/Downloads/clip.mp4 to YouTube", "post this video as unlisted", "publish video.mov with title X". Default privacy is public.
---

# YouTube Upload Skill

Uploads a local video file to YouTube via the Data API v3. Portable across
machines — no hardcoded project paths. The script lives next to this
SKILL.md; OAuth credentials live in `~/.config/youtube-upload/`.

## When to use

The user wants to upload a local video file to YouTube. Triggers:
- "upload <path> to youtube"
- "publish this video"
- "post <file> to my channel"
- Any request mentioning a local video path and YouTube

Do NOT use this skill for: editing existing video metadata only, downloading
videos, livestreaming, or non-YouTube platforms.

## Layout

```
~/.claude/skills/youtube-upload/
├── SKILL.md
└── reference/
    ├── upload.py          # the CLI — portable
    ├── requirements.txt
    ├── README.md
    └── .venv/             # created on first install (per-machine)

~/.config/youtube-upload/   # per-user OAuth state
├── client_secret.json      # user provides (Google Cloud Console)
└── token.pickle            # written by upload.py after first auth
```

## How to invoke

The script's defaults read credentials from `~/.config/youtube-upload/`, so a
typical run from anywhere is:

```sh
SKILL="$HOME/.claude/skills/youtube-upload/reference"
"$SKILL/.venv/bin/python" "$SKILL/upload.py" <video_path> [flags]
```

Flags:
- `--title "..."` — defaults to the filename stem
- `--description "..."`
- `--tags "tag1,tag2"`
- `--privacy public|unlisted|private` — **default: public**
- `--category <int>` — YouTube category ID, default 22 (People & Blogs)
- `--client-secret <path>` / `--token <path>` — override credential paths
  (also via env vars `YT_CLIENT_SECRET` / `YT_TOKEN`)

The script prints `uploaded N%` progress lines and finishes with
`Done. https://youtu.be/<id>`. Run it via `run_in_background` for files
larger than ~5 MB and monitor the output for the final URL.

## First-time setup on a new machine

1. **Install Python deps** (creates the local venv inside the skill folder):
   ```sh
   SKILL="$HOME/.claude/skills/youtube-upload/reference"
   python3 -m venv "$SKILL/.venv"
   "$SKILL/.venv/bin/pip" install -r "$SKILL/requirements.txt"
   ```
2. **Set up OAuth credentials** at https://console.cloud.google.com/apis/credentials:
   - Enable **YouTube Data API v3** for the project
   - **OAuth consent screen** → External → add the user's Google account
     under **Test users**
   - **Credentials → Create OAuth client ID → Desktop app** → Download JSON
3. **Stage the credential file** in the per-user config dir:
   ```sh
   mkdir -p "$HOME/.config/youtube-upload"
   mv ~/Downloads/client_secret*.json "$HOME/.config/youtube-upload/client_secret.json"
   ```
4. First upload opens a browser for consent; `token.pickle` is then cached
   in the same config dir so future runs are non-interactive.

## Authentication flow

If `token.pickle` is absent or scopes changed, the script prints:

> Please visit this URL to authorize this application: https://accounts.google.com/...

When you see this in the output, **surface the URL to the user verbatim** so
they can open it in their browser. The script blocks on a local-port redirect
(`localhost:<random>`); once the user approves, the upload proceeds
automatically. Token is cached with scopes `youtube.upload` +
`youtube.force-ssl` (latter lets the agent also update existing videos'
privacy/metadata).

If the user sees `Error 403: access_denied` with "app has not completed the
Google verification process", they need to add their account under
**Test users** on the OAuth consent screen.

## Updating an already-uploaded video

The cached token has `youtube.force-ssl`, so you can flip privacy or edit
metadata on existing videos without re-uploading:

```sh
SKILL="$HOME/.claude/skills/youtube-upload/reference"
TOKEN="$HOME/.config/youtube-upload/token.pickle"
"$SKILL/.venv/bin/python" -c "
import pickle, sys
from googleapiclient.discovery import build
c = pickle.load(open('$TOKEN','rb'))
build('youtube','v3',credentials=c).videos().update(
    part='status', body={'id':sys.argv[1],'status':{'privacyStatus':'public'}}).execute()
print('ok')" <VIDEO_ID>
```

Swap `status` + body for `snippet` to edit title/description/tags.

## Quota notes

- One upload costs ~1600 of the 10,000-unit daily quota → ~6 uploads/day per
  project before hitting limits.
- A metadata update costs ~50 units.
- 5xx errors are retried automatically with exponential backoff (up to 8
  retries). On quota errors (403 `quotaExceeded`), surface to the user — the
  script does not retry these.

## Failure modes to watch for

- **`Error 403: access_denied`** — user not in Test users list. See setup step 2.
- **`Insufficient Permission`** — token has only `youtube.upload`. Delete
  `~/.config/youtube-upload/token.pickle` and re-run; the broader scope set
  in `upload.py` will be requested.
- **`Missing OAuth client file: ...client_secret.json`** — user hasn't placed
  the JSON in `~/.config/youtube-upload/` yet. See setup step 3.
- **`uploadLimitExceeded`** — channel hit YouTube's daily upload cap.
- **Browser doesn't open** — surface the printed authorize URL to the user.
