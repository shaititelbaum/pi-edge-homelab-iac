#!/usr/bin/env python3
"""
Asynchronous Media Ingestion Worker (asyncio + Telethon)
Polls a configured Telegram channel for new video media and downloads idempotently
using a persistent high-water-mark checkpoint file (last_id.txt).
All credentials are loaded strictly via environment variables.
"""
import asyncio
import os
from telethon import TelegramClient

API_ID = int(os.environ.get("TELEGRAM_API_ID", "0"))
API_HASH = os.environ.get("TELEGRAM_API_HASH", "")
CHANNEL_NAME = os.environ.get("TELEGRAM_CHANNEL_NAME", "MEDIA_IN_TELEGRAM")
DOWNLOAD_DIR = os.environ.get("MEDIA_DOWNLOAD_DIR", "/mnt/nas_shai/media/tvshows")
STATE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(STATE_DIR, "last_id.txt")
SESSION_PATH = os.path.join(STATE_DIR, "session_auto")


async def main() -> None:
    if not API_ID or not API_HASH:
        raise RuntimeError("TELEGRAM_API_ID and TELEGRAM_API_HASH environment variables must be set.")

    client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    await client.start()

    last_downloaded_id = 0
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if content.isdigit():
                last_downloaded_id = int(content)

    highest_seen_id = last_downloaded_id
    print(f"[INFO] Scanning {CHANNEL_NAME} for messages newer than ID {last_downloaded_id}...")

    async for message in client.iter_messages(CHANNEL_NAME, limit=10):
        if message.id <= last_downloaded_id:
            break

        if message.file and (
            (message.file.mime_type and message.file.mime_type.startswith("video/"))
            or message.video
        ):
            filename = message.file.name or f"Episode_{message.id}.mkv"
            target_path = os.path.join(DOWNLOAD_DIR, filename)

            print(f"[DOWNLOAD] Found new media: {filename}")
            await message.download_media(file=target_path)
            print(f"[OK] Saved: {target_path}")

            if message.id > highest_seen_id:
                highest_seen_id = message.id

    with open(DB_FILE, "w", encoding="utf-8") as f:
        f.write(str(highest_seen_id))

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
