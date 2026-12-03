#!/usr/bin/env python3
"""
Telegram Prep Video Streamer - Hugging Face Spaces edition.

All secrets come from the Space's Settings -> Variables and secrets
(environment variables), NEVER from files in this repo:
  TG_API_ID     - number from my.telegram.org
  TG_API_HASH   - string from my.telegram.org
  TG_SESSION    - login session string made ONCE by make_session.py
  TG_CHAT_ID    - numeric id of the chat with the prep videos (make_session.py shows it)
  ACCESS_TOKEN  - a private password YOU invent; your link is /?key=ACCESS_TOKEN

Serves on port 7860 (Hugging Face Docker Space default).
"""

import asyncio
import json
import os

from aiohttp import web
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.types import MessageMediaDocument, DocumentAttributeVideo

API_ID = int(os.environ["TG_API_ID"])
API_HASH = os.environ["TG_API_HASH"]
SESSION = os.environ["TG_SESSION"]
CHAT_ID = int(os.environ["TG_CHAT_ID"])
ACCESS_TOKEN = os.environ["ACCESS_TOKEN"]
PORT = 7860

client = None
LIBRARY = {"chat_id": CHAT_ID, "chat_title": "", "videos": []}
READY = False


# --------------------------------------------------------------------------
def video_info(msg):
    if not isinstance(msg.media, MessageMediaDocument):
        return None
    doc = msg.media.document
    if doc is None:
        return None
    is_video = (doc.mime_type or "").startswith("video")
    duration = w = h = None
    for attr in doc.attributes:
        if isinstance(attr, DocumentAttributeVideo):
            is_video = True
            duration = attr.duration
            w, h = attr.w, attr.h
    if not is_video:
        return None
    name = ""
    for attr in doc.attributes:
        fn = getattr(attr, "file_name", None)
        if fn:
            name = fn
    if not name:
        name = (msg.message or "").strip().split("\n")[0][:80] or f"Video {msg.id}"
    return {
        "message_id": msg.id,
        "title": name,
        "duration_seconds": duration,
        "size_bytes": doc.size,
        "width": w,
        "height": h,
        "date": msg.date.isoformat() if msg.date else None,
    }


async def scan_chat():
    entity = await client.get_entity(CHAT_ID)
    title = getattr(entity, "title", None) or getattr(entity, "first_name", "Chat")
    videos = []
    async for msg in client.iter_messages(entity):
        info = video_info(msg)
        if info:
            videos.append(info)
    videos.reverse()
    LIBRARY.update({"chat_id": CHAT_ID, "chat_title": title, "videos": videos})
    print(f"Scan done: {len(videos)} videos in '{title}'", flush=True)


def result_json():
    msgs = []
    for v in LIBRARY["videos"]:
        msgs.append({
            "id": v["message_id"],
            "type": "message",
            "date": v["date"],
            "text": v["title"],
            "media_type": "video_file",
            "file": v["title"],
            "file_size": v["size_bytes"],
            "duration_seconds": v["duration_seconds"],
            "width": v["width"],
            "height": v["height"],
            "mime_type": "video/mp4",
        })
    return {"name": LIBRARY["chat_title"], "type": "public_channel",
            "id": LIBRARY["chat_id"], "messages": msgs}


def totals():
    secs = sum(v["duration_seconds"] or 0 for v in LIBRARY["videos"])
    size = sum(v["size_bytes"] or 0 for v in LIBRARY["videos"])
    return len(LIBRARY["videos"]), secs, size


# --------------------------------------------------------------------------
def fmt_dur(s):
    if not s:
        return "?"
    h, m = divmod(int(s), 3600)
    m, sec = divmod(m, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def fmt_size(b):
    if not b:
        return "?"
    for unit in ("B", "KB", "MB", "GB"):
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"


@web.middleware
async def auth_middleware(request, handler):
    if request.path == "/health":
        return await handler(request)
    key = request.query.get("key") or request.cookies.get("k")
    if key != ACCESS_TOKEN:
        return web.Response(status=403, text="Private library. Open your full link with ?key=...")
    resp = await handler(request)
    if request.query.get("key"):
        resp.set_cookie("k", ACCESS_TOKEN, max_age=60 * 60 * 24 * 365, httponly=True)
    return resp


async def page_home(request):
    if not READY:
        return web.Response(
            text="<!doctype html><meta charset=utf-8><body style='font-family:system-ui;"
                 "background:#0f1420;color:#e8ecf4;margin:24px'>"
                 "<h2>Scanning your Telegram chat for videos...</h2>"
                 "<p>Wait a minute, then refresh this page.</p></body>",
            content_type="text/html")
    n, secs, size = totals()
    rows = []
    for i, v in enumerate(LIBRARY["videos"], 1):
        rows.append(
            f'<tr><td>{i}</td><td><a href="/watch/{v["message_id"]}">'
            f'{v["title"]}</a></td><td>{fmt_dur(v["duration_seconds"])}</td>'
            f'<td>{fmt_size(v["size_bytes"])}</td></tr>'
        )
    html = f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{LIBRARY['chat_title']} - Prep Videos</title>
<style>body{{font-family:system-ui;background:#0f1420;color:#e8ecf4;margin:24px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:8px;border-bottom:1px solid #26304a;text-align:left}}
a{{color:#6db3ff;text-decoration:none}}a:hover{{text-decoration:underline}}</style></head>
<body><h2>{LIBRARY['chat_title']}</h2>
<p>{n} videos &middot; total {fmt_dur(secs)} &middot; {fmt_size(size)}</p>
<table><tr><th>#</th><th>Video</th><th>Duration</th><th>Size</th></tr>
{''.join(rows)}</table></body></html>"""
    return web.Response(text=html, content_type="text/html")


async def page_watch(request):
    mid = int(request.match_info["mid"])
    html = f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Watch</title><style>body{{background:#000;margin:0;display:flex;
align-items:center;justify-content:center;height:100vh}}
video{{width:100%;max-height:100vh}}</style></head>
<body><video controls autoplay src="/stream/{mid}"></video></body></html>"""
    return web.Response(text=html, content_type="text/html")


async def stream(request):
    mid = int(request.match_info["mid"])
    msg = await client.get_messages(CHAT_ID, ids=mid)
    if msg is None or msg.media is None:
        return web.Response(status=404, text="Video not found")
    doc = msg.media.document
    total = doc.size

    start, end = 0, total - 1
    range_hdr = request.headers.get("Range")
    if range_hdr and range_hdr.startswith("bytes="):
        spec = range_hdr[6:].split(",")[0]
        s, _, e = spec.partition("-")
        if s:
            start = int(s)
        if e:
            end = int(e)
        end = min(end, total - 1)
        status = 206
    else:
        status = 200
    length = end - start + 1

    resp = web.StreamResponse(status=status, headers={
        "Content-Type": doc.mime_type or "video/mp4",
        "Content-Length": str(length),
        "Accept-Ranges": "bytes",
        "Content-Range": f"bytes {start}-{end}/{total}",
    })
    await resp.prepare(request)
    try:
        async for chunk in client.iter_download(
            msg.media, offset=start, request_size=512 * 1024, limit=None
        ):
            if not chunk:
                break
            remaining = end - start + 1
            if len(chunk) > remaining:
                chunk = chunk[:remaining]
            await resp.write(chunk)
            start += len(chunk)
            if start > end:
                break
    except (ConnectionResetError, asyncio.CancelledError):
        pass
    return resp


async def page_library_json(request):
    return web.json_response(LIBRARY)


async def page_result_json(request):
    resp = web.json_response(result_json())
    resp.headers["Content-Disposition"] = "attachment; filename=result.json"
    return resp


async def page_health(request):
    return web.json_response({"ok": True, "ready": READY, "videos": len(LIBRARY["videos"])})


async def on_startup(app):
    global READY
    await client.start()
    me = await client.get_me()
    print(f"Logged in as {me.first_name} (@{me.username})", flush=True)
    await scan_chat()
    READY = True


def main():
    global client
    client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
    app = web.Application(middlewares=[auth_middleware])
    app.router.add_get("/", page_home)
    app.router.add_get("/watch/{mid}", page_watch)
    app.router.add_get("/stream/{mid}", stream)
    app.router.add_get("/library.json", page_library_json)
    app.router.add_get("/result.json", page_result_json)
    app.router.add_get("/health", page_health)
    app.on_startup.append(on_startup)
    web.run_app(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
