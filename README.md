---
title: Prep Video Streamer
emoji: "🎬"
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Telegram Prep Video Streamer — Hugging Face Edition

Streams prep videos from your own Telegram account. Free, no card.
Secrets live ONLY in the Space's settings — never in these files.

## Part A — Make your session string (one time, ~5 minutes)

On a laptop with Python (or in the Termux app on the phone):

```
pip install telethon
python make_session.py
```

- Get **api_id** and **api_hash** free from https://my.telegram.org →
  API development tools.
- The script logs you in (code arrives in your Telegram app), shows your
  chats, you type the number of the prep-videos chat.
- It prints **TG_SESSION** and **TG_CHAT_ID**. Keep that window private —
  the session string is your full Telegram login.

*No laptop?* Termux route: install Termux (F-Droid or Play Store) →
`pkg install python` → `pip install telethon` → run the same script.

## Part B — Create the Space

1. Sign up at **https://huggingface.co** (email only — no card).
2. **New → Space** → name it anything (e.g. `prep-streamer`) →
   SDK: **Docker** → Create. (Public visibility is fine — the app itself
   is locked by your ACCESS_TOKEN; the code contains no secrets.)
3. In the Space, **Files → Add file → Upload files**: upload
   `app.py`, `Dockerfile`, `requirements.txt`, `README.md`
   (do NOT upload make_session.py or any secret).
4. **Settings → Variables and secrets → New secret**, add these 5:

   | Name | Value |
   |---|---|
   | `TG_API_ID` | the number from my.telegram.org |
   | `TG_API_HASH` | the string from my.telegram.org |
   | `TG_SESSION` | the long string from make_session.py |
   | `TG_CHAT_ID` | the chat number from make_session.py |
   | `ACCESS_TOKEN` | **invent your own password**, e.g. a long random word mix |

5. The Space builds (a few minutes) and starts. Your library link is:

   ```
   https://YOUR-USERNAME-prep-streamer.hf.space/?key=YOUR_ACCESS_TOKEN
   ```

   (The exact address is shown at the top of your Space page — "Embed this
   Space" / the direct URL icon.) Open it once with `?key=...`; after that
   a cookie keeps that browser signed in.

## Part C — Load the library into your PrepLadder-style app

Open `https://YOUR-SPACE-URL/result.json?key=YOUR_ACCESS_TOKEN` — it
downloads the video list in Telegram-export format. Import that file in
the app's **Add tab** to get the full library with totals.

## Notes

- **Sleeping:** free Spaces sleep when unused for ~2 days. Opening the
  link wakes the Space — give it 1–2 minutes, then refresh.
- **Re-scan:** after adding new videos to the Telegram chat, restart the
  Space (Settings → Restart) — it re-scans on startup.
- **Safety:** anyone with your `?key=` link can watch the library. If it
  ever leaks, change ACCESS_TOKEN in the secrets and restart.
- If you ever delete the Space, also log the session out in Telegram →
  Settings → Devices.
