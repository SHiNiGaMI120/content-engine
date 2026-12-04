# Quran reels — free pipeline (n8n + GitHub Actions)

Same shape as the workflow in the screenshot, but every part is free and the heavy
rendering happens in GitHub Actions instead of a paid node.

```
daily trigger -> AlQuran Cloud (text) -> pick ayahs -> background (Pexels or generated)
   -> subtitle styles (ASS) -> Gemini title/description/tags -> trigger GitHub render
   -> wait -> poll -> result (metadata + timed ASS) -> Facebook Page / YouTube  [both OFF]
```

## Files

| file | what it is |
|---|---|
| `n8n/quran-reels.json` | importable n8n workflow (n8n 1.x, self-hosted, free) |
| `.github/workflows/reel.yml` | the render: Quran text + recitation + background + ASS + mp4 |
| `engine/reel.py` | the render code (also runs by hand: `python -m engine.reel --surah 105 --ayahs 1-5`) |

## What he has to provide

1. **GitHub** — nothing new. The repo is already his, `GITHUB_TOKEN` just needs
   `actions:write` on `content-engine` (a fine-grained token, 1 repo).
2. **Pexels** (optional) — a free API key from pexels.com/api, only if he wants real
   stock footage. Without it the render draws its own background (night sky, arabesque,
   clouds) and nothing is missing.
3. **Gemini** (optional) — a free AI Studio key, only for auto title/description/tags.
   Without it a clean Arabic template is used.
4. **Facebook Page** (only to post) — the Page id of "Stick Video" (numeric, from
   Page settings, not the profile.php url) and a **Page access token** with
   `pages_manage_posts` + `pages_read_engagement`. The render also needs
   `host_mp4 = true`, because the Graph API wants a public file url.
5. **YouTube** (only to post) — OAuth already exists in the repo (`YT_*` secrets);
   for n8n it needs a YouTube credential added in n8n.

Nothing else. No paid keys, no server: Actions is free on a public repo.

## Import and run

1. n8n → Workflows → **Import from file** → `quran-reels.json`.
2. Set env vars on the n8n instance: `GITHUB_TOKEN`, and if used `PEXELS_API_KEY`,
   `GEMINI_API_KEY`, `FB_PAGE_ID`, `FB_PAGE_TOKEN`, `TELEGRAM_CHAT_ID`.
3. Open **Settings**: surah, ayahs (`1-5`), reciter, owner/repo, and the three flags
   (`upload_youtube`, `post_facebook`, `host_mp4` — all `false`).
4. Hit **Execute workflow** on "Manual test". The daily trigger is disabled until
   he turns it on.

The flow waits ~4 minutes, polls the run until it finishes, then reads
`data/reels/latest.json` (title, description, tags, and the ASS with the real timings).

## Publishing stays off

`upload_youtube` and `post_facebook` are `false` by default and both n8n nodes are
disabled. Nothing is posted without his explicit **انشر** for that exact video.

## Free limits worth knowing

* GitHub Actions on a public repo: free minutes, one reel is ~3-4 minutes of runner.
* AlQuran Cloud and the recitation CDN (`cdn.islamic.network`): free, no key.
* Pexels: 200 requests/hour, free.
* Gemini free tier: a handful of requests per minute — one call per reel is nothing.
