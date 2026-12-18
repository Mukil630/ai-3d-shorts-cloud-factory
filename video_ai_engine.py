#!/usr/bin/env python3
"""
Free Cloud AI Fluid-Physics Image-to-Video Engine (Wan 2.2 Lightning ZeroGPU + LTX-Video Fallback).
- Uses Saravutw/WAN2.2_I2V_LIGHTNING_4-8step_custom (4-step Lightning, Apache 2.0, zero watermark!)
- Automatically uses optional HF_TOKEN env var for 5x daily ZeroGPU quota!
- Gracefully skips remaining clips if ZeroGPU quota pauses -> assembler applies smooth Cinema 2.5D parallax/FX so 1:00 PM upload NEVER fails!
"""
import os
import shutil
import time
from pathlib import Path

from gradio_client import Client, handle_file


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
        wan_client = Client("Saravutw/WAN2.2_I2V_LIGHTNING_4-8step_custom", token=hf_token)
        print(f"[AI VIDEO] Connected to Wan 2.2 Lightning ZeroGPU (hf_auth={bool(hf_token)})", flush=True)
    except Exception as e:
        print(f"[AI VIDEO WARN] Wan 2.2 connect failed: {e}", flush=True)

    results: list[Path | None] = []
    ai_quota_exhausted = False
    generated_count = 0

    for idx, (b, kf) in enumerate(zip(beats, keyframe_paths)):
        out_p = clips_dir / f"clip_{idx:02d}_{b['id']}.mp4"
        if out_p.exists() and out_p.stat().st_size > 40_000:
            print(f"[CLIP CACHED] {out_p.name} ({out_p.stat().st_size // 1024} KB)", flush=True)
            results.append(out_p)
            continue

        if ai_quota_exhausted or generated_count >= max_ai_clips or wan_client is None:
            results.append(None)
            continue

        motion_prompt = b.get("motion_prompt") or (
            "Photorealistic 3D engineering cutaway animation on bright studio background, "
            "smooth realistic physical motion, subtle cinematic studio camera push-in, ultra sharp 3D render"
        )
        dur = min(5.0, max(3.5, float(b.get("target_clip_sec", 4.5))))
        # Optionally use next beat's keyframe as last_image if beat explicitly requests morph_to_next
        last_kf = keyframe_paths[idx + 1] if (b.get("morph_to_next") and idx + 1 < len(keyframe_paths)) else None

        t0 = time.time()
        print(f"[WAN2.2 GEN] {out_p.name} (dur={dur:.1f}s, morph={bool(last_kf)})...", flush=True)
        try:
            res = wan_client.predict(
                input_image=handle_file(str(kf)),
                last_image=handle_file(str(last_kf)) if last_kf else None,
                prompt=motion_prompt,
                steps=4,
                negative_prompt="blurry, low quality, chaotic, deformed, watermark, bad anatomy, shaky camera, text",
                duration_seconds=dur,
                guidance_scale=1,
                guidance_scale_2=1,
                seed=42 + idx,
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
            results.append(out_p)
        except Exception as e:
            err_s = str(e)
            print(f"  [WAN2.2 WARN] {err_s[:180]}", flush=True)
            if "quota" in err_s.lower() or "runs limit" in err_s.lower():
                ai_quota_exhausted = True
                print("  [AI VIDEO] ZeroGPU quota reached — seamlessly switching remaining clips to Cinema 2.5D parallax!", flush=True)
                results.append(None)
            else:
                # Try LTX-Video once for non-quota error
                try:
                    if ltx_client is None:
                        ltx_client = Client("Lightricks/ltx-video-distilled", token=hf_token)
                    res2 = ltx_client.predict(
                        prompt=motion_prompt,
                        negative_prompt="blurry, low quality, chaotic, deformed, watermark, text",
                        input_image_filepath=handle_file(str(kf)),
                        input_video_filepath=None,
                        height_ui=832,
                        width_ui=480,
                        mode="image-to-video",
                        duration_ui=min(4.5, dur),
                        ui_frames_to_use=9,
                        seed_ui=42 + idx,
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
                    results.append(out_p)
                except Exception as e2:
                    print(f"  [LTX WARN] {str(e2)[:140]} -> 2.5D fallback", flush=True)
                    results.append(None)

    return results
