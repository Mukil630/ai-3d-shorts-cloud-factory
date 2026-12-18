#!/usr/bin/env python3
"""
Audio + Cinema SFX Engine for Autonomous 1:00 PM AI 3D Cutaway Shorts Factory.
- Primary: Gemini 2.5 Flash Native Audio Live WebSocket (Voice: Puck)
- Fallback: Gemini REST TTS
- Procedural Cinema SFX: thud_splash, whoosh, sand_pour, quake_rumble, xray_scan, chime
- Strict YouTube Shorts <= 58.0s duration guard!
"""
import asyncio
import json
import math
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

for cand in ["/home/mukil/jarvis-core/.env", ".env"]:
    if Path(cand).exists():
        load_dotenv(cand, override=False)

SR = 44100
LIVE_MODELS = [
    "gemini-2.5-flash-native-audio-latest",
    "gemini-2.5-flash-native-audio-preview-12-2025",
]
REST_MODELS = [
    "gemini-2.5-flash-preview-tts",
    "gemini-3.1-flash-tts-preview",
]


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).decode().strip()
    return float(out)


def clean_voice(in_wav: Path, out_wav: Path, speed: float = 1.07):
    af = ",".join([
        f"aresample={SR}",
        "highpass=f=80",
        "equalizer=f=2800:width_type=h:width=1400:g=2.4",
        "acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120:makeup=2.4",
        "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-52dB",
        "areverse",
        "silenceremove=start_periods=1:start_duration=0.06:start_threshold=-52dB",
        "areverse",
        "apad=pad_dur=0.10",
        f"atempo={max(0.88, min(1.24, speed)):.3f}",
    ])
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(in_wav), "-af", af, "-ar", str(SR), "-ac", "1", str(out_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


async def _synth_live(client: genai.Client, tamil_text: str, out_raw: Path):
    prompt = (
        "Read the following Tamil science and engineering explainer line with crisp, energetic, clear Tamil pronunciation "
        "(like a top viral Tamil educational YouTuber). Speak ONLY the exact Tamil text, zero extra words:\n\n"
        f"{tamil_text}"
    )
    last_err = None
    for model_name in LIVE_MODELS:
        try:
            config = types.LiveConnectConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                    )
                ),
            )
            pcm_chunks = bytearray()
            async with client.aio.live.connect(model=model_name, config=config) as session:
                await session.send_client_content(
                    turns=types.Content(role="user", parts=[types.Part(text=prompt)]),
                    turn_complete=True,
                )
                async for resp in session.receive():
                    sc = getattr(resp, "server_content", None)
                    if sc and getattr(sc, "model_turn", None):
                        for part in sc.model_turn.parts:
                            inline = getattr(part, "inline_data", None)
                            if inline and inline.data:
                                pcm_chunks.extend(inline.data)
                    if sc and getattr(sc, "turn_complete", False):
                        break
            if len(pcm_chunks) > 4000:
                with wave.open(str(out_raw), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(bytes(pcm_chunks))
                return
        except Exception as e:
            last_err = e
            print(f"  [LIVE TTS WARN] {model_name}: {e}", flush=True)
    raise RuntimeError(f"Live TTS failed: {last_err}")


def _synth_rest_fallback(api_key: str, tamil_text: str, out_raw: Path):
    client = genai.Client(api_key=api_key)
    for model_name in REST_MODELS:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=tamil_text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                        )
                    ),
                ),
            )
            for cand in (resp.candidates or []):
                for part in (cand.content.parts or []):
                    inline = getattr(part, "inline_data", None)
                    if inline and inline.data:
                        with wave.open(str(out_raw), "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(24000)
                            wf.writeframes(inline.data)
                        return
        except Exception as e:
            print(f"  [REST TTS WARN] {model_name}: {e}", flush=True)
    raise RuntimeError("All TTS backends failed!")


def _make_sfx_track(timeline: list[dict], total_dur: float) -> np.ndarray:
    n_total = int(math.ceil(total_dur * SR)) + SR
    stereo = np.zeros((n_total, 2), dtype=np.float32)

    t_all = np.arange(n_total, dtype=np.float32) / SR
    pad = (
        0.020 * np.sin(2 * np.pi * 55.0 * t_all)
        + 0.013 * np.sin(2 * np.pi * 82.41 * t_all)
        + 0.008 * np.sin(2 * np.pi * 110.0 * t_all) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.45 * t_all))
    )
    stereo[:, 0] += pad
    stereo[:, 1] += pad * 0.96

    def add_mono(sig: np.ndarray, start_sec: float, gain: float = 1.0, pan: float = 0.0):
        idx = int(start_sec * SR)
        end = min(n_total, idx + len(sig))
        if end <= idx or idx < 0:
            return
        seg = sig[: end - idx] * gain
        l_g = math.cos((pan + 1.0) * math.pi / 4.0)
        r_g = math.sin((pan + 1.0) * math.pi / 4.0)
        stereo[idx:end, 0] += seg * l_g
        stereo[idx:end, 1] += seg * r_g

    rng = np.random.default_rng(77)

    for b in timeline:
        s, d, kind = b["start"], b["duration"], b.get("sfx", "whoosh")
        # Subtle transition whoosh on every scene cut after beat 0
        if s > 0.5:
            tw = np.linspace(0, 0.42, int(0.42 * SR), dtype=np.float32)
            env = np.maximum(0.0, np.sin(np.pi * tw / 0.42)) ** 2
            add_mono(rng.standard_normal(len(tw)).astype(np.float32) * env * 0.12, max(0.0, s - 0.08), gain=0.85)

        if kind == "thud_splash":
            t = np.linspace(0, 0.75, int(0.75 * SR), dtype=np.float32)
            freq = 115.0 * np.exp(-t * 5.2) + 32.0
            boom = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 4.2)
            splash = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 6.5) * 0.25
            add_mono(boom + splash, s + 0.65, gain=0.45)
        elif kind == "sand_pour":
            dur_s = min(3.8, d * 0.72)
            ts = np.linspace(0, dur_s, int(dur_s * SR), dtype=np.float32)
            s_env = np.minimum(1.0, ts / 0.25) * np.minimum(1.0, (ts[-1] - ts) / 0.35)
            add_mono(rng.standard_normal(len(ts)).astype(np.float32) * s_env * 0.055, s + 0.5, gain=0.85)
        elif kind == "granite_lock":
            t2 = np.linspace(0, 0.5, int(0.5 * SR), dtype=np.float32)
            f2 = 92.0 * np.exp(-t2 * 5.5) + 34.0
            add_mono(np.sin(2 * np.pi * np.cumsum(f2) / SR) * np.exp(-t2 * 5.5), s + d * 0.45, gain=0.42)
        elif kind == "quake_rumble":
            dur_q = min(4.2, d * 0.78)
            tq = np.linspace(0, dur_q, int(dur_q * SR), dtype=np.float32)
            q_env = np.maximum(0.0, np.sin(np.pi * tq / tq[-1])) ** 1.3
            rumble = (
                0.55 * np.sin(2 * np.pi * 38.0 * tq)
                + 0.35 * np.sin(2 * np.pi * 52.0 * tq + 1.5 * np.sin(2 * np.pi * 6.0 * tq))
                + 0.22 * rng.standard_normal(len(tq)).astype(np.float32)
            ) * q_env
            add_mono(rumble, s + 0.35, gain=0.22)
        elif kind in ("xray_scan", "chime"):
            tc = np.linspace(0, 1.6, int(1.6 * SR), dtype=np.float32)
            chime = (
                0.48 * np.sin(2 * np.pi * 523.25 * tc)
                + 0.34 * np.sin(2 * np.pi * 659.25 * tc)
                + 0.24 * np.sin(2 * np.pi * 783.99 * tc)
            ) * np.exp(-tc * 2.0)
            add_mono(chime, s + d * 0.38, gain=0.16)

    return stereo


def build_master_audio(beats: list[dict], work_audio_dir: Path, max_dur_sec: float = 57.5) -> dict:
    work_audio_dir.mkdir(parents=True, exist_ok=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY!")

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1alpha"})

    async def synth_all():
        for i, b in enumerate(beats):
            raw_wav = work_audio_dir / f"beat_{i:02d}_raw.wav"
            clean_wav = work_audio_dir / f"beat_{i:02d}_clean.wav"
            if clean_wav.exists() and clean_wav.stat().st_size > 8000:
                print(f"[TTS CACHED] beat {i:02d} ({b['id']})", flush=True)
                continue
            print(f"[TTS GEN] beat {i:02d} ({b['id']})...", flush=True)
            try:
                await _synth_live(client, b["tamil"], raw_wav)
            except Exception as e:
                print(f"  [TTS FALLBACK] {e}", flush=True)
                _synth_rest_fallback(api_key, b["tamil"], raw_wav)
            clean_voice(raw_wav, clean_wav, speed=1.08)

    asyncio.run(synth_all())

    # Check total duration and auto-pace cleanly if > max_dur_sec
    durs = [ffprobe_duration(work_audio_dir / f"beat_{i:02d}_clean.wav") for i in range(len(beats))]
    est_total = sum(durs) + len(beats) * 0.16 + 0.6
    if est_total > max_dur_sec:
        boost = min(1.22, (est_total / max_dur_sec) * 1.03)
        print(f"[DURATION GUARD] {est_total:.1f}s > {max_dur_sec}s -> re-tempo x{boost:.2f}", flush=True)
        for i in range(len(beats)):
            clean_voice(work_audio_dir / f"beat_{i:02d}_raw.wav", work_audio_dir / f"beat_{i:02d}_clean.wav", speed=1.08 * boost)

    timeline = []
    cursor = 0.20
    voice_segs = []
    for i, b in enumerate(beats):
        wpath = work_audio_dir / f"beat_{i:02d}_clean.wav"
        dur = ffprobe_duration(wpath)
        with wave.open(str(wpath), "rb") as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        timeline.append({
            **b,
            "start": round(cursor, 3),
            "end": round(cursor + dur, 3),
            "duration": round(dur, 3),
        })
        voice_segs.append((cursor, pcm))
        cursor += dur + 0.15

    total_dur = round(cursor + 0.45, 3)
    sfx = _make_sfx_track(timeline, total_dur)
    n_total = int(math.ceil(total_dur * SR))
    master = sfx[:n_total].copy()

    for start_s, pcm in voice_segs:
        idx = int(start_s * SR)
        end = min(n_total, idx + len(pcm))
        master[idx:end] *= 0.62
        master[idx:end, 0] += pcm[: end - idx] * 0.94
        master[idx:end, 1] += pcm[: end - idx] * 0.94

    peak = float(np.max(np.abs(master))) + 1e-6
    if peak > 0.95:
        master *= (0.95 / peak)

    master_wav = work_audio_dir / "master_audio.wav"
    pcm16 = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(master_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm16.tobytes())

    tl_obj = {"total_duration": total_dur, "fps": 30, "beats": timeline, "master_wav": str(master_wav)}
    (work_audio_dir / "timeline.json").write_text(json.dumps(tl_obj, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[MASTER AUDIO READY] {total_dur:.2f}s -> {master_wav}", flush=True)
    return tl_obj
