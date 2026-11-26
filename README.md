# Auto Reel Bot (set up once, runs forever)

Gemini writes script -> Edge-TTS voice -> Blender renders blocky-game scenes -> ffmpeg captions -> posted to Instagram. All on GitHub Actions, free.

## One-time setup
1. **Instagram**: switch to a Business/Creator account. At developers.facebook.com create an app, add the
   "Instagram API with Instagram Login" product, add your account as an Instagram tester/role, and click
   *Generate token* (long-lived). Note the token and your Instagram user ID shown there.
2. **Gemini key**: free at aistudio.google.com/apikey.
3. **GitHub token (for auto token refresh)**: Settings > Developer settings > Fine-grained tokens, repo access = this repo only,
   permission *Secrets: Read and write*.
4. Create a **public** GitHub repo, upload all these files.
5. Repo Settings > Secrets and variables > Actions, add: `GEMINI_API_KEY`, `IG_USER_ID`, `IG_ACCESS_TOKEN`, `GH_PAT`.
6. Actions tab > daily-reel > **Run workflow** once to test. After that it runs daily by itself.

## Customize
- Topic/niche: `NICHE` in generate_script.py
- Time: cron line in .github/workflows/daily-reel.yml
- Voice: `TTS_VOICE` (e.g. en-IN-PrabhatNeural)
- Music: drop royalty-free mp3s into /music
