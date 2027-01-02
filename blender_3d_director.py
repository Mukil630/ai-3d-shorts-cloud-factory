#!/usr/bin/env python3
"""
AUTONOMOUS BLENDER 4.2 LTS PYTHON (bpy) 3D CUTAWAY DIRECTOR & SELF-HEALING RENDERER
for Daily 1:00 PM IST YouTube Shorts Factory!
- Uses Gemini 3.5/3.6 to write a custom 4-Act Blender 4.2 Python animation script for ANY topic
  using blender_pbr_toolkit.py (procedural PBR materials, AgX lighting, bloom glare, 3D callouts & arrows).
- Runs Headless Blender Preview QA (`--preview --scale=40`) to guarantee ZERO bpy errors & rich visual output!
- Auto-repairs up to 3 attempts if any Blender Python traceback occurs.
- Renders complete 24fps Blender animation -> FFmpeg upscales & muxes with Gemini 2.5 Tamil Voice + SFX + Pop Captions!
"""
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image, ImageStat

for cand in ["/home/mukil/jarvis-core/.env", ".env"]:
    if Path(cand).exists():
        load_dotenv(cand, override=False)

ROOT = Path(__file__).resolve().parent
TEXT_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
)


def find_blender_binary() -> str | None:
    candidates = [
        os.getenv("BLENDER_PATH", "").strip(),
        "/home/mukil/.local/bin/blender",
        shutil.which("blender") or "",
        "/usr/local/bin/blender",
        "/usr/bin/blender",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def _extract_py(text: str) -> str:
    s = (text or "").strip()
    m = re.search(r"```(?:python|py)?\s*(.*?)\s*```", s, flags=re.S)
    if m:
        s = m.group(1).strip()
    return s


def _run_blender_cmd(blender_bin: str, script_path: Path, extra_args: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    cmd = []
    # Use xvfb-run automatically when DISPLAY is missing (GitHub Actions headless Linux!)
    if not os.getenv("DISPLAY") and shutil.which("xvfb-run"):
        cmd.extend(["xvfb-run", "-a", "-s", "-screen 0 1280x1024x24"])
    cmd.extend([blender_bin, "--background", "--python-use-system-env", "--python-exit-code", "1", "--python", str(script_path), "--"])
    cmd.extend(extra_args)
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{ROOT}:{env.get('PYTHONPATH', '')}"
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)


def _verify_preview_images(preview_dir: Path) -> tuple[bool, str]:
    imgs = sorted(preview_dir.glob("*.jpg")) + sorted(preview_dir.glob("*.png"))
    if len(imgs) < 2:
        return False, f"Expected >=2 preview frames, found {len(imgs)}"
    for p in imgs:
        with Image.open(p) as im:
            st = ImageStat.Stat(im.convert("RGB"))
            if max(st.stddev) < 8.0:
                return False, f"Blank/flat Blender render in {p.name}"
    return True, "ok"


def generate_and_verify_blender_scene(topic_item: dict, script: dict, timeline_path: Path, out_py: Path, work_dir: Path) -> Path:
    blender_bin = find_blender_binary()
    if not blender_bin:
        raise RuntimeError("Blender 4.2 binary not found!")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=api_key, http_options={"timeout": 120000})

    beats_txt = "\n".join(
        f"  Beat {i+1} ({b['start']:.1f}s - {b['end']:.1f}s): {b['caption']}"
        for i, b in enumerate(json.loads(timeline_path.read_text(encoding="utf-8"))["beats"])
    )

    prompt_base = f"""You are an Elite Blender 4.2 LTS (`bpy`) Python 3D Cutaway Animator creating a 1080x1920 vertical YouTube Short animation.

TOPIC: {topic_item['topic']}
ENGINEERING / SCIENCE MECHANISM: {topic_item.get('angle', '')}
TIMED AUDIO BEATS (sync your 4 animation acts strictly to these seconds at 24 fps!):
{beats_txt}

PRE-BUILT STUDIO TOOLKIT AVAILABLE TO IMPORT (`import blender_pbr_toolkit as tk`):
- `scene = tk.clear_scene()` (CRITICAL: ALWAYS call this FIRST and use the returned `scene` — NEVER grab `bpy.context.scene` before `clear_scene()`!)
- `mats = tk.build_materials()` -> dict keys:
  `'studio'`, `'dark_metal'`, `'earth'`, `'concrete'`, `'granite'`, `'steel'`, `'gold'`, `'tissue'`, `'plaque'`, `'titanium'`,
  `'water'`, `'glass'`, `'glow_cyan'`, `'glow_red'`, `'glow_green'`, `'glow_gold'`, `'label_bg'`, `'label_txt'`
- `cam, target = tk.setup_studio_and_render(scene, mats, total_frames, res_scale=res_scale, fps=24)`
- `tk.add_bevel_smooth(obj, width=0.025, segments=2)` (ALWAYS call on hero meshes so edges catch studio rim highlights!)
- `tk.create_pedestal(name="HeroPedestal", radius=2.4, height=0.22, z=-1.6, mats=mats, accent_key="glow_cyan")`
- `tk.create_pipe_tube(name, pts_list_of_3tuples, mat, radius=0.055, parent=None)`
- `tk.create_gear(name, teeth=12, radius=0.55, depth=0.16, loc=(0,0,0), mat=mats["steel"], parent=None)`
- `tk.set_key(obj, data_path, frame, value=None, interp="BEZIER")`
- `tk.set_vis(obj, start_f, end_f)` (hides obj outside [start_f, end_f])
- `tk.create_curved_arrow(name, pts_list_of_3tuples, mat, radius=0.05, parent=None)`
- `tk.create_billboard_callout(name, "SHORT LABEL", (x, y, z), cam, mats["glow_cyan"], mats["label_bg"], mats["label_txt"], size=0.26, parent=None)`

STRICT BLENDER 4.2 LTS SAFETY RULES (MUST FOLLOW 100%):
1. Parse CLI args after `--`: `--timeline <path>`, `--frames-dir <path>`, `--preview-dir <path>`, `--preview` (flag), `--scale <int>`.
2. Use ONLY standard Blender 4.2 `bpy.ops.mesh.primitive_*_add`, `bpy.data.objects.new`, modifiers (`BEVEL`, `SUBSURF`, `WIREFRAME`, `SOLIDIFY`, `BOOLEAN`), and `tk.*` helpers — NEVER use deprecated Blender 2.8/3.x properties like `use_bloom`, `shadow_method`, `blend_method`, `PrincipledBSDF.inputs['Subsurface']`, or external file paths!
3. Build a rich, detailed, multi-part, beveled 3D cutaway engineering/medical/science model for "{topic_item['topic']}" sitting on `tk.create_pedestal(...)`, organized cleanly into 3–4 progressive Acts (Problem / Mechanism X-Ray / Action Physics / Safe Green Climax) with:
   - Smooth animated mechanical/fluid/energy movement across all frames (moving parts, rotating gears, flowing pipe tubes, expanding cutaway shells, animated curved arrows, glowing stress rings shifting red -> green!)
   - Smoothly orbiting & pushing-in `cam` and `target` keyframes so the 3D scene feels like Zack D. Films / NatGeo 3D (keep hero model centered near (0,0,0.6) within radius ~3.5 so nothing ever gets clipped in 9:16 portrait!).
   - 1 crisp 3D billboard callout label per Act positioned cleanly ABOVE the model (z=3.0..3.6).
4. In `--preview` mode: render ONLY 2 hero frames (`frame = int(total_frames * 0.25)` and `int(total_frames * 0.72)`) into `preview_dir` as `p1.png` and `p2.png` (`bpy.ops.render.render(write_still=True)`).
5. In full animation mode: set `scene.render.filepath = str(Path(frames_dir) / "frame_")` and run `bpy.ops.render.render(animation=True)`.
6. Return ONLY clean executable Python code (no text outside the python block)."""

    preview_dir = work_dir / "blender_preview"
    preview_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = work_dir / "blender_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    cur_prompt = prompt_base
    last_err = ""
    for attempt in range(1, len(TEXT_MODELS) + 1):
        model_name = TEXT_MODELS[attempt - 1]
        print(f"[BLENDER AI DIRECTOR] Generating Blender 4.2 bpy scene (attempt {attempt}/{len(TEXT_MODELS)} via {model_name})...", flush=True)
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=cur_prompt,
                config=types.GenerateContentConfig(temperature=0.35),
            )
            code = _extract_py(resp.text)
            if "import bpy" not in code:
                raise ValueError("Generated script missing `import bpy`")
            bootstrap = f"import sys\nif {str(ROOT)!r} not in sys.path:\n    sys.path.insert(0, {str(ROOT)!r})\n"
            full_code = bootstrap + code + "\n"
            # Instant Python syntax gate before spawning Blender!
            compile(full_code, str(out_py), "exec")
            out_py.write_text(full_code, encoding="utf-8")

            # Clear old previews & run Headless Blender QA!
            for old in preview_dir.glob("*"):
                old.unlink(missing_ok=True)
            t0 = time.time()
            proc = _run_blender_cmd(
                blender_bin,
                out_py,
                [
                    "--timeline", str(timeline_path),
                    "--frames-dir", str(frames_dir),
                    "--preview-dir", str(preview_dir),
                    "--preview",
                    "--scale", "45",
                ],
                timeout=180,
            )
            if proc.returncode != 0:
                raise RuntimeError(((proc.stderr or "") + "\n" + (proc.stdout or ""))[-900:])
            ok, why = _verify_preview_images(preview_dir)
            if not ok:
                raise RuntimeError(why)
            print(f"[BLENDER QA PASS in {time.time()-t0:.1f}s] Verified headless Blender 4.2 EEVEE Next render!", flush=True)
            return out_py
        except Exception as e:
            last_err = str(e)
            print(f"  [BLENDER QA RETRY {attempt}] {last_err[:240]}", flush=True)
            cur_prompt = (
                prompt_base
                + f"\n\nPREVIOUS SCRIPT FAILED IN BLENDER 4.2 HEADLESS WITH THIS EXACT ERROR:\n{last_err[-700:]}\n"
                + "Fix this exact bug completely and return ONLY valid working Blender 4.2 Python code."
            )
    raise RuntimeError(f"Blender 3D script failed after 3 QA attempts: {last_err}")


def render_blender_animation_mp4(
    scene_py: Path,
    timeline_path: Path,
    work_dir: Path,
    out_mp4: Path,
    top_badge: str,
    res_scale: int = 100,
) -> tuple[Path, Path]:
    import assembler_3d

    blender_bin = find_blender_binary()
    if not blender_bin:
        raise RuntimeError("Blender 4.2 binary not found!")

    tl = json.loads(timeline_path.read_text(encoding="utf-8"))
    frames_dir = work_dir / "blender_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("frame_*"):
        old.unlink(missing_ok=True)

    t0 = time.time()
    print(f"[BLENDER RENDER] Rendering full 24fps->30fps Blender EEVEE Next animation ({tl['total_duration']:.1f}s, scale={res_scale}%)...", flush=True)
    proc = _run_blender_cmd(
        blender_bin,
        scene_py,
        [
            "--timeline", str(timeline_path),
            "--frames-dir", str(frames_dir),
            "--preview-dir", str(work_dir / "blender_preview"),
            "--scale", str(res_scale),
        ],
        timeout=2400,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Blender render failed:\n{((proc.stderr or '') + (proc.stdout or ''))[-900:]}")

    rendered_frames = sorted(frames_dir.glob("frame_*.jpg")) + sorted(frames_dir.glob("frame_*.png"))
    if len(rendered_frames) < 24:
        raise RuntimeError(f"Too few Blender frames rendered: {len(rendered_frames)}")
    print(f"[BLENDER RENDER OK in {time.time()-t0:.1f}s] {len(rendered_frames)} frames!", flush=True)

    ext = rendered_frames[0].suffix
    # Match exact source fps to audio duration so audio & animation stay 100% locked!
    src_fps = max(10.0, min(30.0, len(rendered_frames) / max(1.0, float(tl["total_duration"]))))
    ass_path = work_dir / "captions.ass"
    assembler_3d.write_pop_captions(tl, top_badge, ass_path)
    ass_esc = str(ass_path.resolve()).replace("\\", "/").replace(":", r"\:")

    # Encode crisp broadcast 1080x1920 @ 30fps + burn kinetic pop captions + mux Gemini 2.5 Tamil audio!
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", f"{src_fps:.3f}",
        "-i", str(frames_dir / f"frame_%04d{ext}"),
        "-i", str(tl["master_wav"]),
        "-vf", f"scale=1080:1920:flags=lanczos,fps=30,unsharp=5:5:0.35:3:3:0.15,ass='{ass_esc}',format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    hero_frame = rendered_frames[min(len(rendered_frames) - 1, int(len(rendered_frames) * 0.65))]
    print(f"[BLENDER MP4 READY] {out_mp4} ({out_mp4.stat().st_size/(1024*1024):.2f} MB)", flush=True)
    return out_mp4, hero_frame
