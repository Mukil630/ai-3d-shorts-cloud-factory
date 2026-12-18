#!/usr/bin/env python3
"""
Creates standalone public GitHub repo Mukil630/ai-3d-shorts-cloud-factory (if missing)
and syncs all required GitHub Actions Secrets cleanly using PyNaCl SealedBox.
"""
import base64
import json
import urllib.error
import urllib.request
from pathlib import Path
from nacl import encoding, public

ENV_PATH = Path("/home/mukil/jarvis-core/.env")
YT_TOKEN_PATH = Path("/home/mukil/stickman-horror-studio/.youtube_token.json")
OWNER = "Mukil630"
REPO = "ai-3d-shorts-cloud-factory"


def load_env() -> dict:
    env = {}
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def gh_req(token: str, method: str, path: str, body=None):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=(json.dumps(body).encode("utf-8") if body is not None else None),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "AI3DShortsFactory/1.0",
            "Content-Type": "application/json",
        },
        method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read().decode("utf-8")
        return r.status, (json.loads(raw) if raw else {})


def main():
    env = load_env()
    gh_tok = env.get("GITHUB_TOKEN", "").strip()
    if not gh_tok:
        raise RuntimeError("Missing GITHUB_TOKEN in /home/mukil/jarvis-core/.env")

    # 1. Ensure public GitHub repo exists (unlimited free GitHub Actions minutes!)
    try:
        st, info = gh_req(gh_tok, "GET", f"/repos/{OWNER}/{REPO}")
        print(f"[REPO EXISTS] https://github.com/{OWNER}/{REPO} (private={info.get('private')})", flush=True)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            st, info = gh_req(gh_tok, "POST", "/user/repos", {
                "name": REPO,
                "description": "Autonomous Daily 1:00 PM IST Photoreal AI 3D Cutaway Tamil Shorts Cloud Factory (NVIDIA NIM FLUX + Wan 2.2 + Gemini 2.5)",
                "private": False,
                "auto_init": False,
            })
            print(f"[REPO CREATED {st}] https://github.com/{OWNER}/{REPO}", flush=True)
        else:
            raise

    # 2. Encrypt and sync all required GitHub Actions Secrets!
    secrets_map = {
        "GEMINI_API_KEY": env.get("GEMINI_API_KEY", ""),
        "NVIDIA_API_KEY": env.get("NVIDIA_API_KEY", ""),
        "CLOUDFLARE_ACCOUNT_ID": env.get("CLOUDFLARE_ACCOUNT_ID", ""),
        "CLOUDFLARE_API_TOKEN": env.get("CLOUDFLARE_API_TOKEN", ""),
        "TELEGRAM_BOT_TOKEN": env.get("TELEGRAM_BOT_TOKEN", ""),
        "TELEGRAM_CHAT_ID": env.get("TELEGRAM_CHAT_ID", "6233907249"),
        "YOUTUBE_TOKEN_JSON": YT_TOKEN_PATH.read_text(encoding="utf-8").strip() if YT_TOKEN_PATH.exists() else "",
    }
    if env.get("HF_TOKEN"):
        secrets_map["HF_TOKEN"] = env["HF_TOKEN"]

    _, pk = gh_req(gh_tok, "GET", f"/repos/{OWNER}/{REPO}/actions/secrets/public-key")
    box = public.SealedBox(public.PublicKey(pk["key"].encode(), encoding.Base64Encoder()))
    for name, val in secrets_map.items():
        if not val:
            print(f"[SKIP EMPTY] {name}", flush=True)
            continue
        enc = base64.b64encode(box.encrypt(val.encode("utf-8"))).decode("utf-8")
        st, _ = gh_req(gh_tok, "PUT", f"/repos/{OWNER}/{REPO}/actions/secrets/{name}", {
            "encrypted_value": enc,
            "key_id": pk["key_id"],
        })
        print(f"[SECRET SYNCED {st}] {name}", flush=True)

    print("CLOUD_REPO_AND_SECRETS_READY", flush=True)


if __name__ == "__main__":
    main()
