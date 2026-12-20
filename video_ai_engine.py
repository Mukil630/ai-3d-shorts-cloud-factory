#!/usr/bin/env python3
"""
V3 Priority Real-Motion AI Video Engine (Wan 2.2 14B Lightning + LTX-Video Fallback):
- Uses authenticated HF_TOKEN for personal ZeroGPU quota (40 min/day on HF PRO = 7/7 clips; 3.5 min/day on Free = 3-4 hero clips!)
- Smart Viral Retention Priority Order: animates Hook (0) -> Problem (1) -> Core X-Ray Reveal (3) -> Climax (4) -> Middle/Outro (2, 5, 6)
  so even on ₹0 free tier, the highest-retention beats ALWAYS get real moving fluid/physics video!
- Automatically scales to 7/7 full moving clips with ZERO code change if HF PRO is enabled!
"""
import os
import shutil
import time
from pathlib import Path

from gradio_client import Client, handle_file


def _priority_order(n: int) -> list[int]:
    preferred = [0, 1, 3, 4, 2, 5, 6]
    order = [i for i in preferred if i < n]
    for i in range(n):
        if i not in order:
            order.append(i)
    return order


def generate_ai_video_clips(
    beats: list[dict],
    keyframe_paths: list[Path],
    clips_dir: Path,
    max_ai_clips: int = 8,
) -> list[Path | None]:
    clips_dir.mkdir(parents=True, exist_ok=True)
    hf_token = os.getenv("HF_TOKEN", "").strip() or None

    wan_client = None
    ltx_client = None
    try:
        wan_client = Client("Saravutw/WAN2.2_I2V_LIGHTNING_4-8step_custom", token=hf_token, verbose=False)
        print(f"[AI VIDEO] Connected to Wan 2.2 14B Lightning ZeroGPU (hf_auth={bool(hf_token)})", flush=True)
    except Exception as e:
        print(f"[AI VIDEO WARN] Wan 2.2 connect failed: {e}", flush=True)

    results: list[Path | None] = [None] * len(beats)
    ai_quota_exhausted = False
    generated_count = 0

    for idx in _priority_order(len(beats)):
        b = beats[idx]
        kf = keyframe_paths[idx]
        out_p = clips_dir / f"clip_{idx:02d}_{b['id']}.mp4"
        if out_p.exists() and out_p.stat().st_size > 40_000:
            print(f"[CLIP CACHED] {out_p.name} ({out_p.stat().st_size // 1024} KB)", flush=True)
            results[idx] = out_p
            continue

        if ai_quota_exhausted or generated_count >= max_ai_clips or wan_client is None:
            continue

        motion_prompt = b.get("motion_prompt") or (
            "Photorealistic 8K cinematic 3D documentary motion: smooth realistic water/mechanical physics "
            "and gentle steady drone camera glide, razor-sharp stable subjects, zero deformation"
        )
        dur = min(5.0, max(3.5, float(b.get("target_clip_sec", 4.8))))

        t0 = time.time()
        print(f"[WAN2.2 14B GEN] beat {idx+1}/{len(beats)} ({out_p.name}, dur={dur:.1f}s)...", flush=True)
        try:
            res = wan_client.predict(
                input_image=handle_file(str(kf)),
                last_image=None,
                prompt=motion_prompt,
                steps=4,
                negative_prompt="blurry, low quality, cartoon, blocky, deformed, distorted geometry, watermark, logo, text, shaky camera, flicker",
                duration_seconds=dur,
                guidance_scale=1,
                guidance_scale_2=1,
                seed=70 + idx * 11,
                randomize_seed=False,
                quality=5,
                scheduler="UniPCMultistep",
                flow_shift=3.0,
                frame_multiplier=16,
                safe_mode=False,
                video_component=True,
                api_name="/generate_video",
            )
            vid = res[0]
            vpath = vid["video"] if isinstance(vid, dict) else vid
            shutil.copy(vpath, out_p)
            generated_count += 1
            print(f"  [WAN2.2 OK in {time.time()-t0:.1f}s] -> {out_p.stat().st_size // 1024} KB", flush=True)
            results[idx] = out_p
        except Exception as e:
            err_s = str(e)
            print(f"  [WAN2.2 WARN] {err_s[:180]}", flush=True)
            if "quota" in err_s.lower() or "runs limit" in err_s.lower():
                ai_quota_exhausted = True
                print("  [AI VIDEO] ZeroGPU daily quota reached — remaining beats smoothly use 8K Cinema 2.5D motion!", flush=True)
            else:
                try:
                    if ltx_client is None:
                        ltx_client = Client("Lightricks/ltx-video-distilled", token=hf_token, verbose=False)
                    res2 = ltx_client.predict(
                        prompt=motion_prompt,
                        negative_prompt="blurry, low quality, cartoon, deformed, watermark, text",
                        input_image_filepath=handle_file(str(kf)),
                        input_video_filepath=None,
                        height_ui=832,
                        width_ui=480,
                        mode="image-to-video",
                        duration_ui=min(4.5, dur),
                        ui_frames_to_use=9,
                        seed_ui=70 + idx,
                        randomize_seed=False,
                        ui_guidance_scale=1.0,
                        improve_texture_flag=True,
                        api_name="/image_to_video",
                    )
                    vid2 = res2[0]
                    vpath2 = vid2["video"] if isinstance(vid2, dict) else vid2
                    shutil.copy(vpath2, out_p)
                    generated_count += 1
                    print(f"  [LTX OK in {time.time()-t0:.1f}s] -> {out_p.stat().st_size // 1024} KB", flush=True)
                    results[idx] = out_p
                except Exception as e2:
                    print(f"  [LTX WARN] {str(e2)[:140]} -> 8K Cinema 2.5D fallback", flush=True)

    print(f"[AI VIDEO SUMMARY] Generated {generated_count}/{len(beats)} real moving Wan 2.2 / LTX clips!", flush=True)
    return results
