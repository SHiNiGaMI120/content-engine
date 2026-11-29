# Content engine
Niches: see niches.json. Writer plans the whole story and number of parts (1-5) up front, locks cast looks, and every part is written from the plan + recaps. Characters stay consistent because every scene image is generated from the saved reference image of each character.
CLI: python cli.py new <niche> | next <id> | list | status <id>. Telegram: bot.py. Daily loop + posting schedule: schedule.json. Posting is "approve" mode by default: nothing is published without /approve.
Needs (secure vault, never chat): GEMINI_API_KEY (text+image, free tier, limits unverified), TELEGRAM_BOT_TOKEN, ALLOWED_CHAT_ID, per-platform tokens (publisher.py).
Run: docker build -t engine . && docker run -d -v data:/data --env-file .env engine
