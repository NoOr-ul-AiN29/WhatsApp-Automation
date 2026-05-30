# faq.py
# -------------------------------------------------------
# PURPOSE:
#   - Load FAQs from data/faq.json
#   - Match an incoming user message to a FAQ answer
#   - Return the best matching answer (or a default reply)
# -------------------------------------------------------

import json
import os


# Path to the FAQ file
FAQ_FILE = os.path.join(os.path.dirname(__file__), "data", "faq.json")

# Default reply when no FAQ matches the user's message
DEFAULT_REPLY = (
    "🤖 Sorry, I didn't understand that.\n\n"
    "You can ask me about:\n"
    "• 🕐 Working hours\n"
    "• 📍 Our location\n"
    "• 💰 Pricing\n"
    "• 🚚 Delivery\n"
    "• 📞 Contact info\n"
    "• 🔄 Refunds\n\n"
    "Or type *hello* to start over!"
)


def load_faqs() -> list[dict]:
    """
    Load and return all FAQs from the JSON file.

    Returns:
        A list of FAQ dicts, each with 'keywords' and 'answer'.
    """
    try:
        with open(FAQ_FILE, "r", encoding="utf-8") as f:
            faqs = json.load(f)
        return faqs
    except FileNotFoundError:
        print(f"[faq] ERROR: FAQ file not found at '{FAQ_FILE}'")
        return []
    except json.JSONDecodeError as e:
        print(f"[faq] ERROR: Could not parse FAQ file — {e}")
        return []


def find_answer(user_message: str) -> str:
    """
    Match the user's message against FAQ keywords and return an answer.

    How it works:
      - Converts the user message to lowercase for case-insensitive matching.
      - Loops through each FAQ entry.
      - Checks if ANY keyword from that FAQ appears in the user message.
      - Returns the answer of the FIRST matching FAQ.
      - If nothing matches, returns the DEFAULT_REPLY.

    Args:
        user_message: The raw text message from the user.

    Returns:
        A reply string to send back to the user.
    """
    if not user_message or not user_message.strip():
        return DEFAULT_REPLY

    # Normalize: lowercase and strip extra spaces
    message_lower = user_message.lower().strip()

    faqs = load_faqs()

    for faq in faqs:
        keywords = faq.get("keywords", [])
        answer   = faq.get("answer", "")

        # Check if any keyword is found anywhere in the user's message
        for keyword in keywords:
            if keyword.lower() in message_lower:
                print(f"[faq] Matched keyword: '{keyword}' → sending answer.")
                return answer

    # No match found
    print(f"[faq] No match found for: '{user_message}'")
    return DEFAULT_REPLY