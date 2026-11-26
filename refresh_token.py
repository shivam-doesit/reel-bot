"""Refreshes the 60-day Instagram token and saves it back into GitHub Secrets, so it never expires."""
import os, subprocess, requests
r = requests.get("https://graph.instagram.com/refresh_access_token",
                 params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_ACCESS_TOKEN"]})
r.raise_for_status()
new = r.json()["access_token"]
subprocess.run(["gh", "secret", "set", "IG_ACCESS_TOKEN", "--repo", os.environ["GITHUB_REPOSITORY"], "--body", new], check=True)
print("Token refreshed and stored.")
