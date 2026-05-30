# whatsapp.py
# -------------------------------------------------------
# PURPOSE:
#   - Send WhatsApp text messages using the WhatsApp Cloud API
#   - Extract the sender's phone number and message text
#     from the incoming webhook payload
# -------------------------------------------------------

import os
import requests
from dotenv import load_dotenv

load_dotenv()

# -------------------------------------------------------
# Load credentials from .env
# -------------------------------------------------------
WHATSAPP_TOKEN   = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID  = os.getenv("PHONE_NUMBER_ID")
WHATSAPP_API_URL = os.getenv("WHATSAPP_API_URL", "https://graph.facebook.com/v19.0")


def send_whatsapp_message(to: str, message: str) -> bool:
    """
    Send a text message to a WhatsApp user via the Cloud API.

    Args:
        to:      The recipient's phone number in international format
                 (e.g. "923001234567" — no '+' or spaces).
        message: The text content to send.

    Returns:
        True  if the message was sent successfully.
        False if something went wrong.
    """
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        print("[whatsapp] ERROR: WHATSAPP_TOKEN or PHONE_NUMBER_ID is missing in .env")
        return False

    url = f"{WHATSAPP_API_URL}/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type":  "application/json",
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type":    "individual",
        "to":                to,
        "type":              "text",
        "text": {
            "preview_url": False,
            "body":        message,
        },
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=10)

        if response.status_code == 200:
            print(f"[whatsapp] ✅ Message sent to {to}")
            return True
        else:
            print(f"[whatsapp] ❌ Failed to send message. "
                  f"Status: {response.status_code} | Response: {response.text}")
            return False

    except requests.exceptions.Timeout:
        print("[whatsapp] ERROR: Request timed out while sending message.")
        return False
    except requests.exceptions.ConnectionError:
        print("[whatsapp] ERROR: Could not connect to WhatsApp API. Check your internet.")
        return False
    except Exception as e:
        print(f"[whatsapp] ERROR: Unexpected error — {e}")
        return False


def extract_message_data(payload: dict) -> tuple[str | None, str | None]:
    """
    Extract the sender's phone number and message text from a
    WhatsApp webhook payload.

    WhatsApp sends a deeply nested JSON structure. This function
    safely navigates it and returns just the two values we need.

    Args:
        payload: The full webhook JSON body as a Python dict.

    Returns:
        A tuple of (phone_number, message_text).
        Either value can be None if extraction fails.

    Webhook payload structure (simplified):
        {
          "entry": [{
            "changes": [{
              "value": {
                "messages": [{
                  "from": "923001234567",
                  "text": { "body": "Hello" }
                }]
              }
            }]
          }]
        }
    """
    try:
        # Navigate the nested structure step by step
        entry   = payload.get("entry", [])
        changes = entry[0].get("changes", [])
        value   = changes[0].get("value", {})

        # Only process if there are actual messages (not status updates)
        messages = value.get("messages", [])
        if not messages:
            return None, None

        message     = messages[0]
        phone       = message.get("from")          # sender's phone number
        msg_type    = message.get("type")          # "text", "image", "audio", etc.

        # We only handle plain text messages for now
        if msg_type != "text":
            print(f"[whatsapp] Non-text message received (type={msg_type}) — ignored.")
            return phone, None

        text = message.get("text", {}).get("body")
        return phone, text

    except (IndexError, KeyError, TypeError) as e:
        print(f"[whatsapp] ERROR: Could not parse webhook payload — {e}")
        return None, None