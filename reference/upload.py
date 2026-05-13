#!/usr/bin/env python3
"""Upload a video file to YouTube using OAuth 2.0 (installed-app flow)."""

from __future__ import annotations

import argparse
import os
import pickle
import sys
import time
from pathlib import Path

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
API_NAME = "youtube"
API_VERSION = "v3"


def default_config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "youtube-upload"

VALID_PRIVACY = {"public", "unlisted", "private"}
RETRIABLE_STATUS = {500, 502, 503, 504}
MAX_RETRIES = 8


def get_authenticated_service(client_secret: Path, token: Path):
    creds = None
    if token.exists():
        with token.open("rb") as f:
            creds = pickle.load(f)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not client_secret.exists():
                sys.exit(
                    f"Missing OAuth client file: {client_secret}\n"
                    "Create one in Google Cloud Console (OAuth 2.0 Client ID, "
                    "type: Desktop app) and save the downloaded JSON here."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
            creds = flow.run_local_server(port=0)
        token.parent.mkdir(parents=True, exist_ok=True)
        with token.open("wb") as f:
            pickle.dump(creds, f)
    return build(API_NAME, API_VERSION, credentials=creds)


def upload(args: argparse.Namespace) -> str:
    video_path = Path(args.file).expanduser().resolve()
    if not video_path.is_file():
        sys.exit(f"Video file not found: {video_path}")

    if args.privacy not in VALID_PRIVACY:
        sys.exit(f"--privacy must be one of {sorted(VALID_PRIVACY)}")

    title = args.title or video_path.stem
    youtube = get_authenticated_service(
        Path(args.client_secret).expanduser(),
        Path(args.token).expanduser(),
    )

    body = {
        "snippet": {
            "title": title[:100],
            "description": args.description or "",
            "tags": [t.strip() for t in args.tags.split(",")] if args.tags else [],
            "categoryId": str(args.category),
        },
        "status": {
            "privacyStatus": args.privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        chunksize=8 * 1024 * 1024,
        resumable=True,
        mimetype="video/*",
    )
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    retry = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                print(f"  uploaded {int(status.progress() * 100)}%")
        except HttpError as e:
            if e.resp.status in RETRIABLE_STATUS and retry < MAX_RETRIES:
                retry += 1
                sleep = min(2**retry, 60)
                print(f"  retriable error {e.resp.status}; sleeping {sleep}s")
                time.sleep(sleep)
                continue
            raise
    video_id = response["id"]
    print(f"Done. https://youtu.be/{video_id}")
    return video_id


def main() -> None:
    p = argparse.ArgumentParser(description="Upload a video to YouTube.")
    p.add_argument("file", help="Path to the video file")
    p.add_argument("--title", help="Video title (default: filename)")
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="", help="Comma-separated tags")
    p.add_argument("--category", type=int, default=22, help="YouTube category ID (default 22: People & Blogs)")
    p.add_argument("--privacy", default="public", help="public | unlisted | private")
    cfg = default_config_dir()
    p.add_argument(
        "--client-secret",
        default=os.environ.get("YT_CLIENT_SECRET", str(cfg / "client_secret.json")),
        help="OAuth client_secret JSON (default: $XDG_CONFIG_HOME/youtube-upload/client_secret.json)",
    )
    p.add_argument(
        "--token",
        default=os.environ.get("YT_TOKEN", str(cfg / "token.pickle")),
        help="Cached OAuth token file (default: $XDG_CONFIG_HOME/youtube-upload/token.pickle)",
    )
    upload(p.parse_args())


if __name__ == "__main__":
    main()
