"""Step 2: voiceover -> Blender frames -> captions -> final 9:16 mp4."""
import asyncio, json, math, os, pathlib, random, subprocess, textwrap, glob
import edge_tts

W, H, FPS = 540, 960, 24
VOICE = os.getenv("TTS_VOICE", "en-US-GuyNeural")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
WORK, OUT = pathlib.Path("work"), pathlib.Path("out")
OUT.mkdir(exist_ok=True)

def run(cmd): subprocess.run([str(c) for c in cmd], check=True)

def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

def tts(text, path):
    try:
        asyncio.run(edge_tts.Communicate(text, VOICE, rate="+8%").save(str(path)))
        assert pathlib.Path(path).stat().st_size > 1000
    except Exception as e:
        print("edge-tts failed, falling back to gTTS:", e)
        from gtts import gTTS
        gTTS(text).save(str(path))

def hex_rgb(h): h = h.lstrip("#"); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]

script = json.loads((WORK / "script.json").read_text())
clips = []
for i, sc in enumerate(script["scenes"]):
    d = WORK / f"scene{i}"; (d / "frames").mkdir(parents=True, exist_ok=True)
    audio = d / "voice.mp3"; tts(sc["narration"], audio)
    frames = math.ceil((duration(audio) + 0.35) * FPS); dur = frames / FPS
    cfgp = d / "cfg.json"
    cfgp.write_text(json.dumps({"action": sc["action"], "map": sc["map"], "color": hex_rgb(script["hero_color"]),
                                "frames": frames, "fps": FPS, "w": W, "h": H, "seed": random.randint(0, 10**6)}))
    run(["blender", "-b", "--factory-startup", "-P", "blender_scene.py", "--", cfgp, d / "frames"])
    (d / "cap.txt").write_text("\n".join(textwrap.wrap(sc["narration"].upper(), 20)))
    vf = (f"drawtext=fontfile={FONT}:textfile={d}/cap.txt:expansion=none:fontsize=44:fontcolor=white:"
          f"borderw=4:bordercolor=black:line_spacing=8:x=(w-text_w)/2:y=h*0.70,format=yuv420p")
    clip = d / "clip.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", FPS, "-i", d / "frames/%04d.png", "-i", audio,
         "-vf", vf, "-af", "apad", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", "-r", FPS, clip])
    clips.append(clip.resolve())

lst = WORK / "list.txt"; lst.write_text("".join(f"file '{c}'\n" for c in clips))
joined = WORK / "joined.mp4"
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])

final = OUT / "final.mp4"
tracks = glob.glob("music/*.mp3") + glob.glob("music/*.m4a") + glob.glob("music/*.wav")
if tracks:  # optional royalty-free background music: drop files into /music
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-stream_loop", "-1", "-i", random.choice(tracks),
         "-filter_complex", "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", final])
else:
    joined.replace(final)
print("Video ready:", final, f"{duration(final):.1f}s")
