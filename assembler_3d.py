#!/usr/bin/env python3
"""
Broadcast 1080x1920 @ 30fps Video Assembler + Kinetic Pop Captions + Viral Thumbnail Builder
for Autonomous 1:00 PM AI 3D Cutaway Shorts Factory.
"""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def ffprobe_dur(p: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(p),
    ]).decode().strip()
    return float(out)


def write_pop_captions(timeline: dict, top_badge: str, ass_path: Path):
    def fmt_ts(sec: float) -> str:
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = sec % 60
        return f"{h}:{m:02d}:{s:05.2f}"

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: PopCap,DejaVu Sans,68,&H00FFFFFF,&H0000D7FF,&H00000000,&HA0000000,-1,0,0,0,100,100,0,0,1,8,4,2,64,64,300,1
Style: TopTag,DejaVu Sans,34,&H00E8F4FF,&H000000FF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,4,2,8,40,40,68,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    total = timeline["total_duration"]
    badge_clean = (top_badge or "3D X-RAY ENGINEERING").upper()[:46]
    lines.append(f"Dialogue: 1,{fmt_ts(0.0)},{fmt_ts(total)},TopTag,,0,0,0,,{badge_clean}")

    highlights = {
        "1,000", "1000", "15ft", "15", "80-TON", "80", "216-ft", "216", "6km", "6",
        "Sand", "Granite", "Earthquake", "absorb", "Hollow", "Sandbox", "Subscribe",
        "Chola", "2", "100%", "ZERO", "Secret", "X-Ray",
    }

    for b in timeline["beats"]:
        words = (b.get("caption") or "").split()
        if not words:
            continue
        chunks = [" ".join(words[i:i + 3]) for i in range(0, len(words), 3)]
        dur_per = b["duration"] / max(1, len(chunks))
        for idx, ch in enumerate(chunks):
            t0 = b["start"] + idx * dur_per
            t1 = min(b["end"], t0 + dur_per + 0.04)
            out_words = []
            for w in ch.split():
                clean_w = w.strip(".,!?-:")
                if clean_w in highlights or any(c.isdigit() for c in clean_w):
                    out_words.append(f"{{\\c&H0000E5FF&}}{w}{{\\c&H00FFFFFF&}}")
                else:
                    out_words.append(w)
            styled = " ".join(out_words)
            pop_anim = "{\\fscx82\\fscy82\\t(0,85,\\fscx108\\fscy108)\\t(85,155,\\fscx100\\fscy100)}"
            lines.append(f"Dialogue: 0,{fmt_ts(t0)},{fmt_ts(t1)},PopCap,,0,0,0,,{pop_anim}{styled}")

    ass_path.write_text("\n".join(lines), encoding="utf-8")


def _prepare_segment(clip_path: Path | None, kf_path: Path, target_dur: float, out_seg: Path, fx_mode: str, idx: int):
    if clip_path and clip_path.exists() and clip_path.stat().st_size > 40_000:
        src_dur = ffprobe_dur(clip_path)
        # Smoothly match target beat duration (if beat is slightly longer than clip, gentle slow-mo up to 1.6x or ping-pong loop!)
        if target_dur <= src_dur * 1.55:
            pts = max(0.72, target_dur / max(0.5, src_dur))
            vf = (
                f"setpts={pts:.4f}*PTS,"
                "fps=30,"
                "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1080:1920,"
                "unsharp=5:5:0.65:3:3:0.35,"
                "eq=contrast=1.04:saturation=1.06,"
                "fade=t=in:st=0:d=0.09"
            )
            subprocess.run([
                "ffmpeg", "-y", "-i", str(clip_path), "-t", f"{target_dur:.3f}",
                "-vf", vf, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                str(out_seg),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            # Seamless forward + gentle slow-mo loop so video NEVER freezes!
            vf = (
                "setpts=1.35*PTS,fps=30,"
                "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1080:1920,unsharp=5:5:0.65:3:3:0.35,eq=contrast=1.04:saturation=1.06,"
                "fade=t=in:st=0:d=0.09"
            )
            subprocess.run([
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(clip_path), "-t", f"{target_dur:.3f}",
                "-vf", vf, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                str(out_seg),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"  [SEG {idx:02d} AI-VIDEO] {clip_path.name} -> {target_dur:.2f}s", flush=True)
        return

    # High-craft Smooth 8K Cinema 2.5D Motion Fallback (silky 1.01->1.08 gentle camera motion, zero over-zoom!)
    frames = max(15, int(round(target_dur * 30)))
    if fx_mode == "quake":
        z_expr = f"1.04+0.05*on/{frames}"
        x_expr = "(iw-iw/zoom)*0.5+sin(on*1.9)*7"
        y_expr = "(ih-ih/zoom)*0.42+cos(on*2.3)*5"
    elif idx % 2 == 0:
        z_expr = f"1.01+0.07*on/{frames}"
        x_expr = "(iw-iw/zoom)*0.5"
        y_expr = "(ih-ih/zoom)*0.40"
    else:
        z_expr = f"1.08-0.07*on/{frames}"
        x_expr = "(iw-iw/zoom)*0.5"
        y_expr = "(ih-ih/zoom)*0.40"

    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
        f"zoompan=z='{z_expr}':d={frames}:x='{x_expr}':y='{y_expr}':s=1080x1920:fps=30,"
        "unsharp=5:5:0.55:3:3:0.25,eq=contrast=1.05:saturation=1.07,"
        "fade=t=in:st=0:d=0.12"
    )
    subprocess.run([
        "ffmpeg", "-y", "-i", str(kf_path),
        "-vf", vf, "-frames:v", str(frames),
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_seg),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  [SEG {idx:02d} CINEMA-2.5D] {kf_path.name} ({fx_mode}) -> {target_dur:.2f}s", flush=True)


def build_viral_thumbnail(hero_img: Path, badge_text: str, out_thumb: Path):
    im = Image.open(hero_img).convert("RGB")
    # Crop/fit clean 1080x1920 Shorts vertical thumbnail (also crisp in 1:1 / 9:16 feeds)
    tw, th = 1080, 1920
    scale = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS)
    left = (im.width - tw) // 2
    top = (im.height - th) // 2
    im = im.crop((left, top, left + tw, top + th))

    draw = ImageDraw.Draw(im, "RGBA")
    # Dark high-contrast top gradient banner for viral hook text
    draw.rectangle([(0, 0), (tw, 330)], fill=(12, 16, 24, 215))
    draw.rectangle([(0, 322), (tw, 332)], fill=(255, 210, 0, 255))

    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    f_big = ImageFont.truetype(font_path, 76)
    f_sub = ImageFont.truetype(font_path, 44)

    lines = [l.strip() for l in badge_text.split("|") if l.strip()]
    l1 = lines[0] if lines else "3D X-RAY SECRET!"
    l2 = lines[1] if len(lines) > 1 else "1000-YEAR ENGINEERING"

    bbox1 = draw.textbbox((0, 0), l1, font=f_big)
    w1 = bbox1[2] - bbox1[0]
    draw.text(((tw - w1) // 2, 72), l1, font=f_big, fill=(255, 224, 20, 255))

    bbox2 = draw.textbbox((0, 0), l2, font=f_sub)
    w2 = bbox2[2] - bbox2[0]
    draw.text(((tw - w2) // 2, 185), l2, font=f_sub, fill=(255, 255, 255, 255))

    im.save(out_thumb, "JPEG", quality=94)
    print(f"[THUMBNAIL READY] {out_thumb} ({out_thumb.stat().st_size // 1024} KB)", flush=True)


def assemble_short_mp4(
    timeline: dict,
    keyframe_paths: list[Path],
    clip_paths: list[Path | None],
    top_badge: str,
    work_dir: Path,
    out_mp4: Path,
) -> Path:
    seg_dir = work_dir / "segs"
    seg_dir.mkdir(parents=True, exist_ok=True)
    beats = timeline["beats"]
    total = timeline["total_duration"]

    concat_lines = []
    for idx, b in enumerate(beats):
        seg_start = 0.0 if idx == 0 else (beats[idx - 1]["end"] + 0.08)
        seg_end = total if idx == len(beats) - 1 else (b["end"] + 0.08)
        seg_dur = max(1.2, seg_end - seg_start)
        seg_p = seg_dir / f"seg_{idx:02d}.mp4"
        fx = "quake" if b.get("sfx") == "quake_rumble" else "smooth"
        _prepare_segment(clip_paths[idx], keyframe_paths[idx], seg_dur, seg_p, fx, idx)
        concat_lines.append(f"file '{seg_p}'")

    concat_txt = seg_dir / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    raw_concat = seg_dir / "concat_raw.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_concat),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    ass_path = work_dir / "captions.ass"
    write_pop_captions(timeline, top_badge, ass_path)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(raw_concat),
        "-i", str(timeline["master_wav"]),
        "-vf", f"ass={ass_path}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(out_mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[FINAL MP4 READY] {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)
    return out_mp4
