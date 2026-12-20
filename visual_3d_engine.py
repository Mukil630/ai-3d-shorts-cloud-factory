#!/usr/bin/env python3
"""
V3 Photoreal 8K Full-Background 3D Keyframe Engine for Daily 1:00 PM IST Shorts Factory:
  - Tier 1 (Primary): Cloudflare Workers AI @cf/black-forest-labs/flux-2-klein-4b
                      2-tile native 9:16 (448x768, ~52 neurons/img -> 7 shots = ONLY 364 neurons/day!)
                      Uses ZERO Hugging Face ZeroGPU seconds so 100% of HF_TOKEN quota goes to Wan 2.2 14B Video!
  - Tier 2 (Failover): Cloudflare Workers AI @cf/black-forest-labs/flux-1-schnell
  - Tier 3 (Failover): Authenticated Hugging Face FLUX.1-schnell Space (HF_TOKEN)
  - Tier 4 (Failover): NVIDIA NIM FLUX (with strict CONTENT_FILTERED + non-black pixel QA gate)
"""
import base64
import io
import json
import os
import re
import shutil
import time
import urllib.request
from pathlib import Path
from PIL import Image, ImageStat

from dotenv import load_dotenv

for cand in ["/home/mukil/jarvis-core/.env", ".env"]:
    if Path(cand).exists():
        load_dotenv(cand, override=False)

STYLE_PREFIX = (
    "Photorealistic 8K Unreal Engine 5 cinematic 3D documentary render, rich full real-world environment with volumetric sunlight, "
    "dramatic natural sky, realistic water and PBR metal/stone/concrete textures, vertical 9:16 portrait cinema framing, "
    "ultra-sharp depth of field, completely clean frame with ZERO logos, ZERO brand badges, ZERO text, ZERO letters, ZERO watermark. "
)

_SANITIZE_RULES = [
    (r"\bnational\s+geographic\b|\bbbc\b|\bdiscovery\s+channel\b", "cinematic documentary"),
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
    """2-tile native 9:16 (448x768) Cloudflare flux-2-klein-4b — ~52 neurons/img, ZERO ZeroGPU usage!"""
    if not acc or not tok:
        return None
    try:
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
        body, ctype_hdr = _build_multipart({
            "prompt": sanitize_prompt(prompt),
            "width": "448",
            "height": "768",
            "steps": "4",
        })
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {tok}",
                "Content-Type": ctype_hdr,
                "User-Agent": "AI3DShortsFactory/3.0",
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
                "User-Agent": "AI3DShortsFactory/3.0",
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


def _call_hf_flux_space(hf_tok: str, prompt: str, seed: int) -> bytes | None:
    try:
        from gradio_client import Client
        c = Client("black-forest-labs/FLUX.1-schnell", token=hf_tok or None, verbose=False)
        res = c.predict(
            prompt=sanitize_prompt(prompt),
            seed=seed,
            randomize_seed=False,
            width=576,
            height=1024,
            num_inference_steps=4,
            api_name="/infer",
        )
        src = res[0] if isinstance(res, (list, tuple)) else res
        raw = Path(src).read_bytes()
        if _is_valid_image_bytes(raw):
            return raw
    except Exception as e:
        print(f"  [HF FLUX SPACE WARN] {str(e)[:140]}", flush=True)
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
                    "User-Agent": "AI3DShortsFactory/3.0",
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
        except Exception as e:
            print(f"  [NV WARN] {model}: {e}", flush=True)
    return None


def generate_keyframes(beats: list[dict], kf_dir: Path) -> list[Path]:
    kf_dir.mkdir(parents=True, exist_ok=True)
    nv_key = os.getenv("NVIDIA_API_KEY", "").strip()
    cf_accounts = [
        ("cf_primary", os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip(), os.getenv("CLOUDFLARE_API_TOKEN", "").strip()),
        ("cf_backup", os.getenv("CLOUDFLARE_BACKUP_ACCOUNT_ID", "").strip(), os.getenv("CLOUDFLARE_BACKUP_API_TOKEN", "").strip()),
        ("cf_backup2", os.getenv("CLOUDFLARE_BACKUP2_ACCOUNT_ID", "").strip(), os.getenv("CLOUDFLARE_BACKUP2_API_TOKEN", "").strip()),
    ]
    cf_accounts = [(n, a, t) for n, a, t in cf_accounts if a and t]
    hf_tok = os.getenv("HF_TOKEN", "").strip()

    nv_disabled = False
    paths = []
    for idx, b in enumerate(beats):
        out_p = kf_dir / f"kf_{idx:02d}_{b['id']}.png"
        if out_p.exists() and _is_valid_image_bytes(out_p.read_bytes()):
            print(f"[KF CACHED] {out_p.name}", flush=True)
            paths.append(out_p)
            continue

        raw_prompt = b["visual_prompt"]
        full_prompt = STYLE_PREFIX + raw_prompt

        img = None
        src = "none"
        for cname, cacc, ctok in cf_accounts:
            img = _call_cloudflare_flux2_klein(cacc, ctok, full_prompt)
            if img:
                src = f"{cname}_flux2_klein"
                break
            img = _call_cloudflare_flux(cacc, ctok, full_prompt)
            if img:
                src = f"{cname}_flux_schnell"
                break
        if not img:
            img = _call_hf_flux_space(hf_tok, full_prompt, seed=100 + idx * 17)
            src = "hf_flux_space"
        if not img and not nv_disabled:
            img = _call_nvidia_nim(nv_key, full_prompt)
            src = "nvidia_nim"
            if not img:
                nv_disabled = True
        if not img:
            raise RuntimeError(f"All image backends failed for beat {idx}: {b['id']}")

        # Upscale cleanly to crisp 576x1024 PNG for Wan 2.2 14B input!
        im = Image.open(io.BytesIO(img)).convert("RGB")
        if im.size != (576, 1024):
            iw, ih = im.size
            tgt_ar = 576 / 1024.0
            if abs((iw / ih) - tgt_ar) > 0.03:
                if (iw / ih) > tgt_ar:
                    nw = int(round(ih * tgt_ar))
                    im = im.crop(((iw - nw) // 2, 0, (iw + nw) // 2, ih))
                else:
                    nh = int(round(iw / tgt_ar))
                    im = im.crop((0, (ih - nh) // 2, iw, (ih + nh) // 2))
            im = im.resize((576, 1024), Image.Resampling.LANCZOS)
        im.save(out_p, format="PNG")
        print(f"[KF OK] {out_p.name} via {src} ({out_p.stat().st_size//1024} KB)", flush=True)
        paths.append(out_p)
        time.sleep(0.3)
    return paths
