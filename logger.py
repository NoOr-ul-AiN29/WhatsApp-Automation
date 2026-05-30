# logger.py
# -------------------------------------------------------
# PURPOSE:
#   - Log every incoming message and outgoing reply to chats.json
#   - Each log entry records: timestamp, phone number,
#     user message, and bot reply
# -------------------------------------------------------

import json
import os
from datetime import datetime


# Path to the conversation log file
CHATS_FILE = os.path.join(os.path.dirname(__file__), "chats.json")


def log_conversation(phone: str, user_message: str, bot_reply: str) -> None:
    """
    Append a conversation entry to chats.json.

    Each entry looks like this:
    {
        "timestamp":    "2024-12-01 14:30:55",
        "phone":        "923001234567",
        "user_message": "Hello",
        "bot_reply":    "👋 Hello! Welcome. How can I help you today?"
    }

    Args:
        phone:        The sender's phone number.
        user_message: The message the user sent.
        bot_reply:    The reply the bot sent back.
    """
    # Build the new log entry
    entry = {
        "timestamp":    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phone":        phone,
        "user_message": user_message,
        "bot_reply":    bot_reply,
    }

    # Load existing logs (start with empty list if file is missing or empty)
    existing_logs = _load_logs()

    # Append the new entry
    existing_logs.append(entry)

    # Write back to file
    _save_logs(existing_logs)

    print(f"[logger] 📝 Logged conversation from {phone}")


def _load_logs() -> list[dict]:
    """
    Load existing log entries from chats.json.

    Returns:
        A list of log entry dicts (empty list if file doesn't exist or is empty).
    """
    if not os.path.exists(CHATS_FILE):
        return []

    try:
        with open(CHATS_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except json.JSONDecodeError:
        print("[logger] WARNING: chats.json is corrupted. Starting fresh.")
        return []
    except Exception as e:
        print(f"[logger] ERROR: Could not read chats.json — {e}")
        return []


def _save_logs(logs: list[dict]) -> None:
    """
    Write the full log list to chats.json.

    Args:
        logs: The complete list of conversation log entries.
    """
    try:
        with open(CHATS_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[logger] ERROR: Could not write to chats.json — {e}")