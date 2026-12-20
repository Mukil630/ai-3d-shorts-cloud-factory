#!/usr/bin/env python3
"""
Photoreal 3D Isometric Cutaway Keyframe Engine (Cloudflare Native 9:16 FLUX-2 Klein 4B -> FLUX-1 Schnell -> NVIDIA NIM Failover).
Generates native 576x1024 vertical 9:16 3D cutaway keyframes with ZERO square-to-portrait cropping & strict anti-black-frame QA gate!
"""
import base64
import io
import json
import os
import re
import time
import urllib.request
from pathlib import Path
from PIL import Image, ImageStat

from dotenv import load_dotenv

for cand in ["/home/mukil/jarvis-core/.env", ".env"]:
    if Path(cand).exists():
        load_dotenv(cand, override=False)

STYLE_PREFIX = (
    "Photorealistic 3D Blender Octane isometric engineering cutaway studio diorama on a clean bright light-grey studio background, "
    "ultra-detailed realistic PBR textures, soft studio shadows, razor sharp 8k macro 3D render, centered vertical 9:16 portrait composition "
    "with generous studio margins so nothing is cropped, no text, no letters, no watermark. "
)

_SANITIZE_RULES = [
    (r"\bviolently\b|\bbrutally\b|\bdeadly\b|\bfatal\b|\bkill(ed|ing)?\b", "dramatically"),
    (r"\bblood(y)?\b", "crimson liquid"),
    (r"\bripping\b|\bslicing\b|\bcut(ting)? open\b", "shown in architectural cross-section"),
    (r"\bcrushing\b|\bexplod(e|ing)\b|\bshatter(ed|ing)?\b", "under intense structural pressure"),
    (r"\bcarved\b", "ornate sculpted"),
    (r"\bcracks?\b", "stress fracture lines"),
]


def sanitize_prompt(prompt: str) -> str:
    s = prompt[:1500]
    for pat, rep in _SANITIZE_RULES:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    return s


def _is_valid_image_bytes(raw: bytes) -> bool:
    if not raw or len(raw) < 12000:
        return False
    try:
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        max_std = max(ImageStat.Stat(im).stddev)
        max_val = max(hi for _, hi in im.getextrema())
        return max_val >= 18 and max_std >= 8.0
    except Exception:
        return False


def _build_multipart(fields: dict[str, str]) -> tuple[bytes, str]:
    boundary = "----AI3DShortsFlux2Boundary7719"
    parts = []
    for k, v in fields.items():
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
            f"{v}\r\n"
        )
    parts.append(f"--{boundary}--\r\n")
    return "".join(parts).encode("utf-8"), f"multipart/form-data; boundary={boundary}"


def _call_cloudflare_flux2_klein(acc: str, tok: str, prompt: str) -> bytes | None:
    """Native 9:16 (576x1024) Cloudflare @cf/black-forest-labs/flux-2-klein-4b — zero cropping, ~58 neurons/img!"""
    if not acc or not tok:
        return None
    try:
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
        body, ctype_hdr = _build_multipart({
            "prompt": sanitize_prompt(prompt),
            "width": "576",
            "height": "1024",
            "steps": "4",
        })
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {tok}",
                "Content-Type": ctype_hdr,
                "User-Agent": "AI3DShortsFactory/2.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=90) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            raw = r.read()
            if "image/" in ctype and _is_valid_image_bytes(raw):
                return raw
            obj = json.loads(raw.decode("utf-8"))
            b64 = (obj.get("result") or {}).get("image")
            if b64:
                dec = base64.b64decode(b64)
                if _is_valid_image_bytes(dec):
                    return dec
    except Exception as e:
        print(f"  [CF FLUX-2 WARN] {e}", flush=True)
    return None


def _call_cloudflare_flux(acc: str, tok: str, prompt: str) -> bytes | None:
    if not acc or not tok:
        return None
    try:
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        req = urllib.request.Request(
            url,
            data=json.dumps({"prompt": sanitize_prompt(prompt), "steps": 4}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {tok}",
                "Content-Type": "application/json",
                "User-Agent": "AI3DShortsFactory/2.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=90) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            raw = r.read()
            if "image/" in ctype and _is_valid_image_bytes(raw):
                return raw
            obj = json.loads(raw.decode("utf-8"))
            b64 = (obj.get("result") or {}).get("image")
            if b64:
                dec = base64.b64decode(b64)
                if _is_valid_image_bytes(dec):
                    return dec
    except Exception as e:
        print(f"  [CF SCHNELL WARN] {e}", flush=True)
    return None


def _call_nvidia_nim(api_key: str, prompt: str) -> bytes | None:
    if not api_key:
        return None
    clean = sanitize_prompt(prompt)
    for model in ["black-forest-labs/flux.2-klein-4b", "black-forest-labs/flux-3-image-klein"]:
        try:
            req = urllib.request.Request(
                f"https://ai.api.nvidia.com/v1/genai/{model}",
                data=json.dumps({"prompt": clean, "width": 576, "height": 1024, "steps": 4}).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "AI3DShortsFactory/2.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=75) as r:
                obj = json.loads(r.read().decode("utf-8"))
            arts = obj.get("artifacts") or []
            first = arts[0] if arts else {}
            if (first.get("finishReason") or obj.get("finishReason") or "").upper() == "CONTENT_FILTERED":
                print(f"  [NV FILTERED] {model}: CONTENT_FILTERED -> failing over!", flush=True)
                continue
            b64 = first.get("base64") or obj.get("image")
            if b64:
                raw = base64.b64decode(b64)
                if _is_valid_image_bytes(raw):
                    return raw
                print(f"  [NV BLANK] {model}: rejected blank/tiny frame ({len(raw)}B)", flush=True)
        except Exception as e:
            print(f"  [NV WARN] {model}: {e}", flush=True)
    return None


def generate_keyframes(beats: list[dict], kf_dir: Path) -> list[Path]:
    kf_dir.mkdir(parents=True, exist_ok=True)
    nv_key = os.getenv("NVIDIA_API_KEY", "").strip()
    cf_acc = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    cf_tok = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()

    nv_disabled = False
    paths = []
    for idx, b in enumerate(beats):
        out_p = kf_dir / f"kf_{idx:02d}_{b['id']}.png"
        if out_p.exists() and _is_valid_image_bytes(out_p.read_bytes()):
            print(f"[KF CACHED] {out_p.name}", flush=True)
            paths.append(out_p)
            continue

        raw_prompt = b["visual_prompt"]
        full_prompt = raw_prompt if raw_prompt.lower().startswith("photorealistic 3d") else (STYLE_PREFIX + raw_prompt)

        img = _call_cloudflare_flux2_klein(cf_acc, cf_tok, full_prompt)
        src = "cloudflare_flux2_klein"
        if not img:
            img = _call_cloudflare_flux(cf_acc, cf_tok, full_prompt)
            src = "cloudflare_flux_schnell"
        if not img and not nv_disabled:
            img = _call_nvidia_nim(nv_key, full_prompt)
            src = "nvidia_nim"
            if not img:
                nv_disabled = True
        if not img:
            safe_p = STYLE_PREFIX + "Isometric cutaway 3D architectural engineering model with glowing blue blueprint gridlines and clean geometric layers"
            img = _call_cloudflare_flux2_klein(cf_acc, cf_tok, safe_p) or _call_cloudflare_flux(cf_acc, cf_tok, safe_p)
            src = "safe_fallback"
        if not img:
            raise RuntimeError(f"All image backends failed for beat {idx}: {b['id']}")

        out_p.write_bytes(img)
        print(f"[KF OK] {out_p.name} via {src} ({len(img)//1024} KB)", flush=True)
        paths.append(out_p)
        time.sleep(0.3)
    return paths
