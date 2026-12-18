#!/usr/bin/env python3
"""
AUTONOMOUS DAILY 1:00 PM IST AI 3D CUTAWAY SHORTS CLOUD FACTORY
Completely independent from tea-kadai-cloud-factory!

Pipeline (₹0 Cloud Cost):
  1. Same-day dedup guard (prevents duplicate 1:00 PM upload on backup cron!)
  2. Pick next PENDING topic from topics_3d_queue.json (or --launch-thanjavur-today debut!)
  3. Gemini 2.5 Flash grounded 7-beat (~52-56s) Tamil 3D X-Ray script
  4. Gemini 2.5 Flash Native Audio (Puck) + Procedural Cinema SFX + <=58s Duration Guard
  5. Unlimited Free NVIDIA NIM FLUX photoreal 9:16 3D cutaway keyframes (+ Cloudflare failover)
  6. Free Wan 2.2 Lightning ZeroGPU Image-to-Video AI Physics Clips (+ Cinema 2.5D fallback)
  7. Broadcast 1080x1920 @ 30fps FFmpeg assembly + Kinetic Pop Captions + Viral Thumbnail
  8. YouTube Data API v3 Scheduled Public at 1:00 PM IST + Pinned Comment + Telegram Alert!
"""
import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from dotenv import load_dotenv

for cand in ["/home/mukil/jarvis-core/.env", ".env"]:
    if Path(cand).exists():
        load_dotenv(cand, override=False)

import audio_3d_engine
import visual_3d_engine
import video_ai_engine
import assembler_3d
import script_3d_engine
import publisher_3d

IST = timezone(timedelta(hours=5, minutes=30))
ROOT = Path(__file__).resolve().parent
QUEUE_PATH = ROOT / "topics_3d_queue.json"
WORK_DIR = ROOT / "work_build"


def load_queue() -> list[dict]:
    return json.loads(QUEUE_PATH.read_text(encoding="utf-8"))


def save_queue(q: list[dict]):
    QUEUE_PATH.write_text(json.dumps(q, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def already_published_today(q: list[dict]) -> dict | None:
    today = datetime.now(IST).strftime("%Y-%m-%d")
    for item in q:
        if item.get("status") in ("PUBLISHED", "SCHEDULED") and (item.get("published_ist") or "").startswith(today):
            return item
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--launch-thanjavur-today", action="store_true", help="Build & launch today's 55s Thanjavur 3D X-Ray debut Short")
    ap.add_argument("--schedule-ist", default="13:00", help="IST publish time HH:MM or 'now'")
    ap.add_argument("--dry-run", action="store_true", help="Render locally without uploading to YouTube")
    ap.add_argument("--force", action="store_true", help="Bypass same-day dedup guard")
    args = ap.parse_args()

    q = load_queue()
    if not args.force and not args.dry_run:
        prev = already_published_today(q)
        if prev:
            print(f"[DEDUP GUARD] Already published today's 1:00 PM 3D Short: {prev['id']} ({prev.get('video_id')}) -> SKIP!", flush=True)
            return

    if args.launch_thanjavur_today:
        topic_item = q[0]
        script = script_3d_engine.get_debut_thanjavur_script()
        run_dir = WORK_DIR / "debut_thanjavur_3d"
    else:
        pending = [x for x in q if x.get("status") == "PENDING"]
        if not pending:
            raise RuntimeError("No PENDING topics in topics_3d_queue.json! Refill queue.")
        topic_item = pending[0]
        script = script_3d_engine.generate_3d_short_script(topic_item)
        run_dir = WORK_DIR / topic_item["id"].lower()

    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "script.json").write_text(json.dumps(script, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[TOPIC] {topic_item['id']}: {script['title']}", flush=True)

    beats = script["beats"]

    # Step 1: Gemini 2.5 Native Tamil Audio + Cinema SFX
    timeline = audio_3d_engine.build_master_audio(beats, run_dir / "audio", max_dur_sec=57.5)

    # Step 2: Photoreal 9:16 3D Cutaway Keyframes (reuse verified presets if debut!)
    kf_dir = run_dir / "keyframes"
    kf_dir.mkdir(parents=True, exist_ok=True)
    for idx, b in enumerate(beats):
        preset = b.get("preset_kf")
        if preset and Path(preset).exists():
            dst = kf_dir / f"kf_{idx:02d}_{b['id']}.png"
            if not dst.exists():
                shutil.copy(preset, dst)
    kf_paths = visual_3d_engine.generate_keyframes(beats, kf_dir)

    # Step 3: Free Cloud Wan 2.2 Lightning AI Physics Video Clips (reuse verified presets if debut!)
    clips_dir = run_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    for idx, b in enumerate(beats):
        preset_c = b.get("preset_clip")
        if preset_c and Path(preset_c).exists():
            dst = clips_dir / f"clip_{idx:02d}_{b['id']}.mp4"
            if not dst.exists():
                shutil.copy(preset_c, dst)
    clip_paths = video_ai_engine.generate_ai_video_clips(beats, kf_paths, clips_dir, max_ai_clips=len(beats))

    # Step 4: Broadcast 1080x1920 @ 30fps Assembly + Kinetic Pop Captions + Viral Thumbnail
    out_mp4 = run_dir / f"{topic_item['id']}_AI_3D_Short_1080x1920.mp4"
    out_thumb = run_dir / f"{topic_item['id']}_thumbnail.jpg"
    assembler_3d.assemble_short_mp4(
        timeline=timeline,
        keyframe_paths=kf_paths,
        clip_paths=clip_paths,
        top_badge=script.get("top_badge", "3D X-RAY ENGINEERING"),
        work_dir=run_dir,
        out_mp4=out_mp4,
    )
    assembler_3d.build_viral_thumbnail(kf_paths[0], script.get("thumb_badge", "3D X-RAY SECRET! | ENGINEERING"), out_thumb)

    if args.dry_run:
        print(f"[DRY-RUN COMPLETE] {out_mp4} | {out_thumb}", flush=True)
        return

    # Step 5: Publish / Schedule for 1:00 PM IST on YouTube + Telegram Alert!
    pub = publisher_3d.publish_3d_short(out_mp4, out_thumb, script, schedule_ist=args.schedule_ist)
    topic_item["status"] = "SCHEDULED" if pub["publish_at"] != "IMMEDIATE_PUBLIC" else "PUBLISHED"
    topic_item["video_id"] = pub["video_id"]
    topic_item["shorts_url"] = pub["shorts_url"]
    topic_item["published_ist"] = datetime.now(IST).isoformat(timespec="seconds")
    save_queue(q)
    print(f"[LAUNCH COMPLETE] {pub['shorts_url']} ({pub['publish_at']})", flush=True)


if __name__ == "__main__":
    main()
