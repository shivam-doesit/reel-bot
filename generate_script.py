"""Step 1: ask Gemini (free tier) for a fresh short script + scene list."""
import json, os, pathlib, re, requests

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
KEY = os.environ["GEMINI_API_KEY"]
# EDIT THIS to change what your channel is about:
NICHE = os.getenv("NICHE", "funny, surprising or wholesome mini-stories and fun facts told in a blocky low-poly toy-game world")

ACTIONS = ["walk", "run", "jump", "wave", "dance", "fall", "idle"]
MAPS = ["grass", "obby", "lava", "city"]

history = json.loads(pathlib.Path("history.json").read_text())
recent = [h["title"] for h in history[-40:]]

prompt = f"""You write 20-30 second vertical short-video scripts. Niche: {NICHE}.
Do NOT repeat these earlier titles/topics: {recent}
Never mention trademarked game names or brands.
Return ONLY JSON in this shape:
{{
 "title": "short title",
 "caption": "1-2 sentence Instagram caption",
 "hashtags": ["#tag1", "... 6-8 tags"],
 "hero_color": "#RRGGBB",
 "scenes": [ {{"narration": "1-2 short spoken sentences", "action": one of {ACTIONS}, "map": one of {MAPS}}} ]
}}
Use 5-7 scenes. First scene must be a strong hook. Last scene should end with a punchline or a call to follow."""

url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}"
r = requests.post(url, json={
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
}, timeout=120)
r.raise_for_status()
text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
data = json.loads(re.sub(r"^```json|```$", "", text.strip()))

# sanitize
if not re.fullmatch(r"#[0-9a-fA-F]{6}", data.get("hero_color", "")):
    data["hero_color"] = "#3b82f6"
for s in data["scenes"]:
    if s.get("action") not in ACTIONS: s["action"] = "idle"
    if s.get("map") not in MAPS: s["map"] = "grass"
assert 3 <= len(data["scenes"]) <= 10, "bad scene count"

pathlib.Path("work").mkdir(exist_ok=True)
pathlib.Path("work/script.json").write_text(json.dumps(data, indent=2))
print("Script:", data["title"])
