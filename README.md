# youtube-upload (Claude Code skill)

Uploads a local video file to YouTube via the Data API v3. Portable — no
hardcoded paths; OAuth credentials live in `~/.config/youtube-upload/`.

## Install as a Claude Code skill

```sh
git clone https://github.com/mengbingrock/youtube-upload-skill ~/.claude/skills/youtube-upload
SKILL="$HOME/.claude/skills/youtube-upload/reference"
python3 -m venv "$SKILL/.venv"
"$SKILL/.venv/bin/pip" install -r "$SKILL/requirements.txt"
```

Then in Claude Code: `/youtube-upload` (or just ask it to upload a video).

## Standalone CLI

```sh
.venv/bin/python reference/upload.py path/to/video.mp4 --privacy public
```

See [`SKILL.md`](SKILL.md) for the full skill contract Claude reads, and
[`reference/README.md`](reference/README.md) for the CLI details and the
one-time Google Cloud Console setup.
