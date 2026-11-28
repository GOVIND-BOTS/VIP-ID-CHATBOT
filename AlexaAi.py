import logging
import os
import random
from typing import Optional, Tuple

from dotenv import load_dotenv
from hydrogram import Client, filters
from hydrogram.types import Message
from pymongo import MongoClient
from pymongo.collection import Collection

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
LOGGER = logging.getLogger("vip-id-chatbot")


def required_env(name: str, *fallbacks: str) -> str:
    value = os.getenv(name)
    if not value:
        for fallback in fallbacks:
            value = os.getenv(fallback)
            if value:
                LOGGER.warning(
                    "%s is deprecated; please rename it to %s.",
                    fallback,
                    name,
                )
                break
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value.strip()


try:
    API_ID = int(required_env("API_ID"))
except ValueError as exc:
    raise RuntimeError("API_ID must be a valid integer.") from exc

API_HASH = required_env("API_HASH")
SESSION_STRING = required_env("SESSION_STRING", "SESSION_NAME")
MONGO_URL = required_env("MONGO_URL")

app = Client(
    "vip_id_chatbot",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
)

mongo = MongoClient(
    MONGO_URL,
    serverSelectionTimeoutMS=10000,
    connectTimeoutMS=10000,
    socketTimeoutMS=20000,
)
word_collection: Collection = mongo["Word"]["WordDb"]
vip_collection: Collection = mongo["VipDb"]["Vip"]


def message_key(message: Optional[Message]) -> Optional[str]:
    if not message:
        return None
    if message.text:
        return message.text.strip() or None
    if message.sticker:
        return message.sticker.file_unique_id
    return None


def message_payload(message: Message) -> Optional[Tuple[str, str]]:
    if message.text:
        return message.text, "text"
    if message.sticker:
        return message.sticker.file_id, "sticker"
    return None


async def send_saved_reply(client: Client, message: Message, key: str) -> None:
    records = list(word_collection.find({"word": key}, {"text": 1, "check": 1}))
    if not records:
        return

    record = random.choice(records)
    value = record.get("text")
    if not value:
        return

    if record.get("check") == "sticker":
        await message.reply_sticker(value)
    else:
        await message.reply_text(value)


async def handle_message(client: Client, message: Message) -> None:
    key = message_key(message)
    if not key:
        return

    is_private = message.chat.type == "private"
    if not is_private and vip_collection.find_one({"chat_id": message.chat.id}):
        return

    if message.reply_to_message:
        replied_user = getattr(message.reply_to_message, "from_user", None)
        replied_user_id = getattr(replied_user, "id", None)

        try:
            me = await client.get_me()
        except Exception:
            LOGGER.exception("Could not identify the logged-in Telegram account.")
            return

        if replied_user_id == me.id:
            await send_saved_reply(client, message, key)
            return

        # In groups, learn a response when someone replies to another user's message.
        if not is_private:
            trigger = message_key(message.reply_to_message)
            payload = message_payload(message)
            if trigger and payload:
                value, kind = payload
                word_collection.update_one(
                    {"word": trigger, "text": value, "check": kind},
                    {"$setOnInsert": {"word": trigger, "text": value, "check": kind}},
                    upsert=True,
                )
        return

    await send_saved_reply(client, message, key)


@app.on_message(
    filters.command("alive", prefixes=["/", ".", "?", "-"]) & filters.group
)
async def alive_command(client: Client, message: Message) -> None:
    await message.reply_text("**VIP ID Chatbot is running.**")


@app.on_message(
    (filters.text | filters.sticker)
    & filters.incoming
    & ~filters.bot
    & (filters.private | filters.group)
)
async def vip_chatbot(client: Client, message: Message) -> None:
    try:
        await client.send_chat_action(message.chat.id, "typing")
        await handle_message(client, message)
    except Exception:
        LOGGER.exception(
            "Message handler failed (chat_id=%s, message_id=%s).",
            message.chat.id,
            message.id,
        )


def main() -> None:
    try:
        mongo.admin.command("ping")
        LOGGER.info("MongoDB connection successful.")
        LOGGER.info("Starting VIP ID Chatbot...")
        app.run()
    finally:
        mongo.close()


if __name__ == "__main__":
    main()
