"""Fetch a clip Abu sent to the bot when it is over Telegram's 20 MB Bot API limit.

  python3 tg_fetch.py MESSAGE_ID OUT.mp4

Logs in as the bot over Telegram's full client API (MTProto, files up to 2 GB) with TG_API_ID, TG_API_HASH and
CRAVE_TELEGRAM_TOKEN from the environment. Only a video from the owner's private chat with the bot is accepted.
"""
import asyncio
import os
import sys

from telethon import TelegramClient
from telethon.sessions import StringSession

OWNER = 976973080  # same owner check as the n8n bot


async def main(msg_id: int, out: str) -> None:
    client = TelegramClient(StringSession(), int(os.environ["TG_API_ID"]), os.environ["TG_API_HASH"])
    await client.start(bot_token=os.environ["CRAVE_TELEGRAM_TOKEN"])
    try:
        # private-chat messages share the bot's own message ids, so no chat is needed to look one up
        msg = await client.get_messages(None, ids=msg_id)
        if msg is None or msg.sender_id != OWNER or not msg.is_private:
            sys.exit(f"message {msg_id} is not a clip from the owner's chat with the bot")
        if not (msg.video or msg.gif or (msg.document and (msg.document.mime_type or "").startswith("video/"))):
            sys.exit(f"message {msg_id} has no video")
        await client.download_media(msg, file=out)
    finally:
        await client.disconnect()
    print(f"clip from Telegram message {msg_id}: {os.path.getsize(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), sys.argv[2]))
