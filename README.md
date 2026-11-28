# VIP ID Chatbot

A Telegram user-session chatbot that learns text and sticker replies in groups and reuses saved replies in private chats and groups. MongoDB stores learned replies and the VIP-chat exclusion list.

## Runtime

- Python 3.9+
- Hydrogram (modern Pyrogram-compatible Telegram MTProto framework)
- MongoDB

## Required environment variables

| Variable | Description |
| --- | --- |
| `API_ID` | Telegram API ID from https://my.telegram.org |
| `API_HASH` | Telegram API hash from https://my.telegram.org |
| `SESSION_STRING` | Authorized Telegram user session string |
| `MONGO_URL` | MongoDB connection URI |
| `LOG_LEVEL` | Optional log level; defaults to `INFO` |

The old `SESSION_NAME` variable is still accepted as a temporary fallback. Rename it to `SESSION_STRING` when updating your deployment.

## Run locally

1. Install Python 3.9 or newer.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `sample.env` to `.env` and fill in the required values.
4. Start the app: `python AlexaAi.py`.

## Docker

Build and run:

```sh
docker build -t vip-id-chatbot .
docker run --env-file .env vip-id-chatbot
```

## Notes

- Keep `API_HASH`, `SESSION_STRING`, and `MONGO_URL` private. Never commit real credentials.
- The bot skips chats listed in the `VipDb.Vip` MongoDB collection.
- Learned replies are stored in the `Word.WordDb` collection.
