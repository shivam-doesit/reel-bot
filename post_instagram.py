"""Step 3: publish out/final.mp4 as a Reel via the Instagram API (resumable upload, no hosting needed)."""
import json, os, pathlib, sys, time, requests

API = "https://graph.instagram.com/v21.0"
UID, TOKEN = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
script = json.loads(pathlib.Path("work/script.json").read_text())
video = pathlib.Path("out/final.mp4").read_bytes()
caption = f"{script['caption']}\n\n{' '.join(script['hashtags'])}\n#AIgenerated"

def check(r):
    if not r.ok: sys.exit(f"Instagram API error {r.status_code}: {r.text}")
    return r.json()

c = check(requests.post(f"{API}/{UID}/media", data={
    "media_type": "REELS", "upload_type": "resumable", "caption": caption, "access_token": TOKEN}))
cid = c["id"]
uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v21.0/{cid}"
check(requests.post(uri, headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(video))}, data=video))

for _ in range(40):  # wait up to ~10 min for processing
    st = check(requests.get(f"{API}/{cid}", params={"fields": "status_code", "access_token": TOKEN}))["status_code"]
    print("status:", st)
    if st == "FINISHED": break
    if st in ("ERROR", "EXPIRED"): sys.exit("Instagram failed to process the video")
    time.sleep(15)
else:
    sys.exit("Timed out waiting for processing")

pub = check(requests.post(f"{API}/{UID}/media_publish", data={"creation_id": cid, "access_token": TOKEN}))
print("Published:", pub)

h = pathlib.Path("history.json"); hist = json.loads(h.read_text())
hist.append({"title": script["title"], "date": time.strftime("%Y-%m-%d")})
h.write_text(json.dumps(hist[-200:], indent=1))
