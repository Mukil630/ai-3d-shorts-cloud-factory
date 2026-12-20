#!/usr/bin/env python3
"""
Gemini 2.5 Flash Grounded Script & 3D Cutaway Director for Daily 1:00 PM AI 3D Shorts Factory.
Generates 7-8 beat (~52-56s) Tamil viral engineering/science explainer scripts + photoreal 3D cutaway
keyframe prompts + Wan 2.2 fluid-physics motion prompts + Tamil-first YouTube metadata.
"""
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

for cand in ["/home/mukil/jarvis-core/.env", ".env"]:
    if Path(cand).exists():
        load_dotenv(cand, override=False)


def _extract_json(text: str) -> dict:
    s = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, flags=re.S)
    if m:
        s = m.group(1)
    else:
        i, j = s.find("{"), s.rfind("}")
        if i != -1 and j > i:
            s = s[i : j + 1]
    return json.loads(s)


def generate_3d_short_script(topic_item: dict) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY!")
    client = genai.Client(api_key=api_key)

    topic_title = topic_item["topic"]
    category = topic_item.get("category", "ENGINEERING_XRAY")
    key_angle = topic_item.get("angle", "")

    sys_prompt = """You are a viral Tamil 3D X-Ray Engineering & Science YouTube Shorts Showrunner (like Zack D. Films + AI Mayajalam).
Return ONLY valid JSON matching this exact schema:
{
  "video_type": "SHORT",
  "title": "Tamil-first viral Shorts title with 1-2 emojis, <= 85 chars (e.g., 1000 வருட சோழர் இன்ஜினியரிங் அதிசயம்! 😱🔥 #Shorts)",
  "top_badge": "SHORT UPPERCASE ENGLISH HEADER <= 40 CHARS (e.g., 3D X-RAY ENGINEERING • THANJAVUR)",
  "thumb_badge": "LINE 1 (<=18 CHARS) | LINE 2 (<=22 CHARS)",
  "description": "3-line crisp Tamil + English YouTube Shorts description + 6 relevant hashtags",
  "tags": ["10 to 12 high-search Tamil & English tags"],
  "pinned_comment": "1 engaging Tamil question to drive comments (e.g., அடுத்த 3D X-Ray வீடியோ எந்த ரகசியத்தை பத்தி போடலாம்? 👇🔥)",
  "beats": [
    {
      "id": "b01_hook",
      "tamil": "Energetic spoken Tamil sentence (10-16 words, natural spoken Tamil, NO English brackets or stage directions, NO symbols)",
      "caption": "Punchy Tanglish/English 5-9 word pop caption matching the Tamil line",
      "sfx": "one of: thud_splash, sand_pour, granite_lock, quake_rumble, xray_scan, chime, whoosh",
      "visual_prompt": "Photorealistic 8K Unreal Engine 5 documentary 3D cinematic scene with FULL real-world environment, realistic sky/mountains/ocean/architecture and volumetric sunlight (or dramatic dark-lit translucent anatomical/engineering cross-section built inside a real location — NEVER a floating toy on a plain white/grey box!), ultra-detailed PBR textures, ZERO logos, ZERO brand names, ZERO text, ZERO watermarks",
      "motion_prompt": "Smooth photorealistic 3D documentary cinema motion: specific realistic physical fluid/mechanical motion + steady cinematic drone/orbit camera glide, sharp stable subjects, zero deformation",
      "morph_to_next": false,
      "target_clip_sec": 4.5
    }
  ]
}
STRICT RULES:
1. Exactly 7 beats total (targeting 50-56 seconds total spoken Tamil duration!).
2. Beat 1 MUST be an instant 3-second visual problem/failure hook (NO 'Welcome', NO 'Hello friends'!).
3. Beats 2-6 reveal step-by-step X-ray / cutaway physical proof (foundation, cross-section, glowing stress/airflow/fluid/particles, red-to-green safety shift).
4. Beat 7 is a grand climax reveal + quick natural Tamil subscribe hook.
5. Every visual_prompt MUST place the 3D engineering/science subject inside a FULL, RICH, REAL-WORLD CINEMATIC ENVIRONMENT (real sky, mountains, ocean, city, space, or richly lit macro chamber with volumetric sunlight & reflections — NEVER a plain blank white/grey studio void, and NEVER write brand names like 'National Geographic' or 'BBC' so ZERO logos or watermarks appear!).
6. 100% advertiser-friendly Green-Dollar YPP safe educational facts only. NEVER use the Tamil word 'மாப்ள'."""

    user_prompt = (
        f"Create a jaw-dropping 7-beat 55-second 3D X-Ray Cutaway Tamil YouTube Short on:\n"
        f"TOPIC: {topic_title}\n"
        f"CATEGORY: {category}\n"
        f"KEY ENGINEERING/SCIENCE ANGLE: {key_angle}\n\n"
        "Verify real-world engineering/scientific numbers accurately. Return ONLY pure JSON."
    )

    last_err = None
    for model_name in ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.8-flash"]:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=0.55,
                    response_mime_type="application/json",
                ),
            )
            data = _extract_json(resp.text)
            if isinstance(data.get("beats"), list) and len(data["beats"]) >= 5:
                data["video_type"] = "SHORT"
                # Ensure Tamil Unicode hook in title
                if not re.search(r"[\u0B80-\u0BFF]", data.get("title", "")):
                    data["title"] = f"3D ரகசியம்! 😱🔥 {data.get('title', topic_title)}"[:92]
                return data
        except Exception as e:
            last_err = e
            print(f"[SCRIPT WARN] {model_name}: {e}", flush=True)
    raise RuntimeError(f"Script generation failed: {last_err}")


def get_debut_thanjavur_script() -> dict:
    """Locked, verified 7-beat ~52s debut viral script for Today's 1:00 PM IST Launch!"""
    return {
        "video_type": "SHORT",
        "title": "1000 வருட சோழர் இன்ஜினியரிங் அதிசயம்! 😱🔥 Thanjavur Sandbox Secret #Shorts",
        "top_badge": "CHOLA 3D X-RAY • THANJAVUR",
        "thumb_badge": "1000-YEAR SECRET! | SANDBOX FOUNDATION",
        "description": (
            "காவிரி டெல்டாவின் மென்மையான களிமண்ணில் 1,000 வருஷமா தஞ்சை பெரிய கோவில் "
            "1 இன்ச் கூட சாயாம நிக்க காரணம் சோழர்களின் 3D 'Sandbox Foundation' ரகசியம்தான்! 🏛️🔥\n\n"
            "How the 1,000-year-old Thanjavur Brihadeeswarar Temple survives earthquakes on soft Kaveri river clay "
            "using ancient Chola Sandbox Foundation & Hollow Vimana engineering! 🤯✨\n\n"
            "#shorts #thanjavur #thanjavurperiyakovil #cholaarchitecture #tamilhistory #engineeringmarvel #tamilshorts"
        ),
        "tags": [
            "thanjavur periya kovil",
            "thanjavur temple secret",
            "chola engineering tamil",
            "sandbox foundation",
            "brihadeeswarar temple",
            "raja raja cholan",
            "tamil shorts",
            "3d engineering tamil",
            "80 ton stone secret",
            "tea kadai bench stories",
        ],
        "pinned_comment": (
            "1000 வருஷம் முன்னாடியே சோழர்கள் பண்ண இந்த Sandbox Foundation உங்களை ஆச்சரியப்படுத்திச்சா? 😱🏛️ "
            "அடுத்த 3D X-Ray வீடியோ எந்த தமிழ்நாடு/அறிவியல் ரகசியத்தை பத்தி போடலாம்னு கீழே கமெண்ட் பண்ணுங்க! 👇🔥"
        ),
        "beats": [
            {
                "id": "b01_mud_hook",
                "tamil": "காவிரி களிமண்ணுல சாதாரண கோவில் தூணை வச்சா, ரெண்டே செகண்ட்ல இப்படி சாய்ஞ்சு முழுகிடும்!",
                "caption": "Kaveri clay-la pillar vacha, 2 sec-la saanjidum!",
                "sfx": "thud_splash",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/nv01_mud_sink.png",
                "preset_clip": "/home/mukil/ai-3d-shorts-studio/clips/clip01_mud_sink.mp4",
                "visual_prompt": "Ornate South Indian granite temple pillar leaning into wet Kaveri mud cross-section",
                "motion_prompt": "Heavy temple pillar tilts and sinks into wet clay with brown mud splashing outward",
            },
            {
                "id": "b02_riddle",
                "tamil": "அப்போ ஆயிரம் வருஷமா தஞ்சாவூர் பெரிய கோவில் ஒரு இன்ச் கூட சாயாம எப்படி நிக்குது தெரியுமா?",
                "caption": "1,000 years-aa 1 inch kooda saayama eppadi?",
                "sfx": "whoosh",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/shot01_mud_sink.png",
                "visual_prompt": "Majestic carved South Indian Chola stone temple tower diorama on clean studio backdrop",
                "motion_prompt": "Smooth slow cinematic 3D orbit around ornate Chola stone temple tower",
            },
            {
                "id": "b03_sand_pit",
                "tamil": "சோழர்கள் முதல்ல பதினைஞ்சு அடி ஆழம் தோண்டி, உள்ள தங்க ஆற்று மணலை குஷன் மாதிரி நிரப்புனாங்க!",
                "caption": "15ft deep pit -> Golden River Sand Cushion!",
                "sfx": "sand_pour",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/shot03_granite_lock.png",
                "preset_clip": "/home/mukil/ai-3d-shorts-studio/clips/clip02_sand_fill.mp4",
                "visual_prompt": "Deep earth cutaway pit with glowing cyan blueprint lines filled by pouring golden sand",
                "motion_prompt": "Golden river sand pouring into glowing blue wireframe foundation pit",
            },
            {
                "id": "b04_granite_lock",
                "tamil": "அதுக்கு மேல சிமெண்டே இல்லாம, ராட்சத கருங்கல் தளங்களை பஸில் மாதிரி இன்டர்லாக் பண்ணி பூட்டுனாங்க!",
                "caption": "Zero Cement! Interlocking Granite Slabs Locked!",
                "sfx": "granite_lock",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/shot04_earthquake_wave.png",
                "preset_clip": "/home/mukil/ai-3d-shorts-studio/clips/clip03_granite_slab.mp4",
                "visual_prompt": "Interlocking grey granite foundation rim resting on golden river sand inside earth cutaway",
                "motion_prompt": "Glowing blue blueprint gridlines illuminate granite foundation locked over golden sand",
            },
            {
                "id": "b05_quake_absorb",
                "tamil": "நிலநடுக்கம் வந்தா கூட, இந்த மணல் அடுக்கு மொத்த அதிர்வையும் உறிஞ்சிடும் — கோவில் ஆடவே ஆடாது!",
                "caption": "Earthquake Shockwaves-a Sand Layer absorb pannidum!",
                "sfx": "quake_rumble",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/nv04_quake_glow.png",
                "visual_prompt": "Glowing fiery-orange seismic wave lines hitting outer clay walls and stopping at golden sand cushion",
                "motion_prompt": "Glowing orange seismic shockwaves surge across outer clay while golden sand stays steady",
            },
            {
                "id": "b06_hollow_vimana",
                "tamil": "இதோட முடியல! இருநூத்தி பதினாறு அடி கோபுரம் உள்ளே காலியா இருக்குறதால எடை பாதியா குறையுது!",
                "caption": "216-ft Hollow Vimana -> Half Weight, Green Safe!",
                "sfx": "xray_scan",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/nv05_hollow_xray.png",
                "visual_prompt": "Stepped granite temple tower in X-ray half cutaway showing glowing green hollow chamber and white upward arrows",
                "motion_prompt": "Stepped granite temple cutaway reveals glowing emerald interior and rising white airflow arrows",
            },
            {
                "id": "b07_80ton_climax",
                "tamil": "ஆறு கிலோமீட்டர் ராம்ப் போட்டு எண்பது டன் கல்லை உச்சியில வச்சாங்க! அடுத்த த்ரீடி ரகசியத்துக்கு சப்ஸ்கிரைப் பண்ணுங்க!",
                "caption": "6km Ramp + 80-TON Cap! Subscribe for Daily 3D Secrets!",
                "sfx": "chime",
                "preset_kf": "/home/mukil/ai-3d-shorts-studio/keyframes/shot06_80ton_ramp_climax.png",
                "visual_prompt": "Two royal elephants pulling 80-ton granite dome capstone up inclined ramp to sunlit Thanjavur temple golden spire",
                "motion_prompt": "Elephants pull giant granite capstone up ramp while sunbeams shine off golden temple pinnacle",
            },
        ],
    }
