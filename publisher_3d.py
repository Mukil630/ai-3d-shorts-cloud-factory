#!/usr/bin/env python3
"""
Official YouTube Data API v3 Publisher + 1:00 PM IST Scheduler + Telegram Executive Alert
for Autonomous Daily 1:00 PM AI 3D Cutaway Shorts Factory (@TeaKadaiBenchStories).
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

IST = timezone(timedelta(hours=5, minutes=30))
EXPECTED_CHANNEL_KEYWORD = "tea kadai bench"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube",
]


def send_telegram(text: str):
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "6233907249").strip()
    if not bot_token or not chat_id:
        print("[TELEGRAM SKIP] Missing credentials", flush=True)
        return
    try:
        payload = json.dumps({"chat_id": chat_id, "text": text[:3900], "disable_web_page_preview": False}).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            r.read()
        print("[TELEGRAM SENT]", flush=True)
    except Exception as e:
        print(f"[TELEGRAM ERR] {e}", flush=True)


def get_youtube_service():
    raw = os.getenv("YOUTUBE_TOKEN_JSON", "").strip()
    if raw:
        creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
    else:
        local_p = Path("/home/mukil/stickman-horror-studio/.youtube_token.json")
        if not local_p.exists():
            raise RuntimeError("Missing YOUTUBE_TOKEN_JSON env var and local token file!")
        creds = Credentials.from_authorized_user_file(str(local_p), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def compute_publish_at_iso(schedule_ist: str | None) -> str | None:
    if not schedule_ist or schedule_ist.lower() == "now":
        return None
    hh, mm = [int(x) for x in schedule_ist.strip().split(":")]
    now = datetime.now(IST)
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if (target - now).total_seconds() >= 120:
        return target.isoformat()
    return None


def publish_3d_short(video_path: Path, thumb_path: Path | None, script: dict, schedule_ist: str = "13:00") -> dict:
    yt = get_youtube_service()
    ch_res = yt.channels().list(part="snippet", mine=True).execute()
    items = ch_res.get("items", [])
    if not items:
        raise RuntimeError("No YouTube channel found!")
    ch_title = items[0]["snippet"].get("title", "")
    if EXPECTED_CHANNEL_KEYWORD not in ch_title.lower():
        raise RuntimeError(f"SAFETY GUARD BLOCKED UPLOAD: connected to '{ch_title}' instead of Tea Kadai Bench!")

    publish_at = compute_publish_at_iso(schedule_ist)
    title = script["title"][:99]
    if "#shorts" not in title.lower():
        title = (title[:90].rstrip() + " #Shorts")[:99]

    body = {
        "snippet": {
            "title": title,
            "description": script.get("description", ""),
            "tags": script.get("tags", ["Tamil", "3D Engineering", "Shorts"])[:15],
            "categoryId": "28",  # Science & Technology
            "defaultLanguage": "ta",
            "defaultAudioLanguage": "ta",
        },
        "status": {
            "privacyStatus": "private" if publish_at else "public",
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        },
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at

    print(f"[YOUTUBE UPLOAD] '{ch_title}' -> {title} (publishAt={publish_at or 'IMMEDIATE PUBLIC'})", flush=True)
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=4 * 1024 * 1024)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st:
            print(f"  Upload {int(st.progress() * 100)}%", flush=True)

    vid_id = resp["id"]
    shorts_url = f"https://youtube.com/shorts/{vid_id}"
    watch_url = f"https://youtube.com/watch?v={vid_id}"
    studio_url = f"https://studio.youtube.com/video/{vid_id}/edit"

    if thumb_path and thumb_path.exists():
        try:
            yt.thumbnails().set(videoId=vid_id, media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg")).execute()
            print("[THUMBNAIL UPLOADED OK]", flush=True)
        except Exception as e:
            print(f"[THUMBNAIL WARN] {e}", flush=True)

    comment_id = None
    pinned_text = (script.get("pinned_comment") or "").strip()
    if pinned_text:
        try:
            c_res = yt.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": vid_id,
                        "topLevelComment": {"snippet": {"textOriginal": pinned_text}},
                    }
                },
            ).execute()
            comment_id = c_res.get("id")
            print(f"[COMMENT POSTED] {comment_id}", flush=True)
        except Exception as e:
            print(f"[COMMENT WARN] {e}", flush=True)

    when_label = f"SCHEDULED PUBLIC at {publish_at}" if publish_at else "LIVE PUBLIC NOW"
    send_telegram(
        f"🔥 1:00 PM AI 3D X-RAY SHORT LAUNCHED BOSS!\n\n"
        f"Title: {title}\n"
        f"Status: {when_label}\n"
        f"Shorts URL: {shorts_url}\n"
        f"Studio: {studio_url}\n"
        f"Engine: NVIDIA NIM FLUX + Wan 2.2 AI Video + Gemini 2.5 Tamil Voice (₹0 Cloud Factory!)"
    )

    return {
        "video_id": vid_id,
        "shorts_url": shorts_url,
        "watch_url": watch_url,
        "studio_url": studio_url,
        "publish_at": publish_at or "IMMEDIATE_PUBLIC",
        "comment_id": comment_id,
        "title": title,
    }
