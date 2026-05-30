# app.py
# -------------------------------------------------------
# PURPOSE:
#   Main FastAPI application for the WhatsApp Automation Bot.
#
#   Run with:
#       uvicorn app:app --reload --port 8000
#
#   Endpoints:
#     GET  /           — health check / welcome page
#     GET  /webhook    — Meta webhook verification (one-time setup)
#     POST /webhook    — receives incoming WhatsApp messages
#     GET  /logs       — view all logged conversations
#     GET  /faqs       — view all FAQs
# -------------------------------------------------------

import os
from fastapi import FastAPI, Request, Query, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from dotenv import load_dotenv

from faq       import find_answer, load_faqs
from whatsapp  import send_whatsapp_message, extract_message_data
from logger    import log_conversation

# -------------------------------------------------------
# Load environment variables from .env
# -------------------------------------------------------
load_dotenv()

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

# -------------------------------------------------------
# FastAPI app instance
# -------------------------------------------------------
app = FastAPI(
    title="WhatsApp Automation Bot",
    description="A simple FAQ-based WhatsApp auto-reply bot using FastAPI and WhatsApp Cloud API.",
    version="1.0.0",
)


# -------------------------------------------------------
# Route 1: Health Check
# -------------------------------------------------------
@app.get("/")
async def root():
    """
    Simple health check endpoint.
    Visit http://localhost:8000/ to confirm the server is running.
    """
    return JSONResponse(content={
        "status":  "running",
        "message": "WhatsApp Automation Bot is live! 🚀",
        "docs":    "Visit /docs for API documentation.",
    })


# -------------------------------------------------------
# Route 2: Webhook Verification (GET)
# Meta calls this once when you set up the webhook in the
# Facebook Developer Portal to confirm your server is real.
# -------------------------------------------------------
@app.get("/webhook")
async def verify_webhook(
    hub_mode:         str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge:    str = Query(None, alias="hub.challenge"),
):
    """
    Verify the webhook with Meta (Facebook).

    Meta sends a GET request with these query parameters when you
    register the webhook in the Developer Portal. We confirm our
    VERIFY_TOKEN matches and echo back the challenge string.

    Steps to set up:
      1. Deploy this app (use ngrok for local testing).
      2. Go to: developers.facebook.com → Your App → WhatsApp → Configuration
      3. Add webhook URL: https://your-ngrok-url.ngrok.io/webhook
      4. Set verify token to match VERIFY_TOKEN in your .env
      5. Meta will call this endpoint automatically to verify.
    """
    if not VERIFY_TOKEN:
        print("[webhook] ERROR: VERIFY_TOKEN is not set in .env")
        raise HTTPException(status_code=500, detail="Server configuration error.")

    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        print("[webhook] ✅ Webhook verified successfully by Meta!")
        # Must return the challenge as plain text — not JSON
        return PlainTextResponse(content=hub_challenge, status_code=200)

    print(f"[webhook] ❌ Verification failed. "
          f"Expected token: '{VERIFY_TOKEN}' | Got: '{hub_verify_token}'")
    raise HTTPException(status_code=403, detail="Webhook verification failed.")


# -------------------------------------------------------
# Route 3: Receive Incoming Messages (POST)
# Meta sends a POST request here every time a user messages you.
# -------------------------------------------------------
@app.post("/webhook")
async def receive_message(request: Request):
    """
    Receive and process incoming WhatsApp messages.

    Flow:
      1. Parse the incoming JSON payload from Meta.
      2. Extract the sender's phone number and their message text.
      3. Find a matching FAQ answer.
      4. Send the reply back via WhatsApp Cloud API.
      5. Log the conversation to chats.json.
      6. Return HTTP 200 to Meta (required — Meta retries if not 200).
    """
    try:
        payload = await request.json()
    except Exception:
        # If the body isn't valid JSON, just acknowledge it
        return JSONResponse(content={"status": "ok"}, status_code=200)

    print(f"[webhook] Incoming payload: {payload}")

    # ------------------------------------------------------------------
    # Step 1: Extract phone number and message text from the payload
    # ------------------------------------------------------------------
    phone, user_message = extract_message_data(payload)

    # If no message content (e.g. it was a delivery status update), skip
    if not phone:
        return JSONResponse(content={"status": "ok"}, status_code=200)

    if not user_message:
        print(f"[webhook] No text message from {phone} — skipping auto-reply.")
        return JSONResponse(content={"status": "ok"}, status_code=200)

    print(f"[webhook] 📩 Message from {phone}: '{user_message}'")

    # ------------------------------------------------------------------
    # Step 2: Find a matching FAQ answer
    # ------------------------------------------------------------------
    bot_reply = find_answer(user_message)

    # ------------------------------------------------------------------
    # Step 3: Send the reply
    # ------------------------------------------------------------------
    sent = send_whatsapp_message(to=phone, message=bot_reply)

    if sent:
        print(f"[webhook] ✅ Reply sent to {phone}")
    else:
        print(f"[webhook] ⚠️  Reply failed for {phone} — logging anyway.")

    # ------------------------------------------------------------------
    # Step 4: Log the conversation regardless of send success
    # ------------------------------------------------------------------
    log_conversation(
        phone=phone,
        user_message=user_message,
        bot_reply=bot_reply,
    )

    # ------------------------------------------------------------------
    # IMPORTANT: Always return 200 to Meta.
    # If you return any other status, Meta will keep retrying the request.
    # ------------------------------------------------------------------
    return JSONResponse(content={"status": "ok"}, status_code=200)


# -------------------------------------------------------
# Route 4: View All Conversation Logs (GET)
# -------------------------------------------------------
@app.get("/logs")
async def view_logs():
    """
    Return all logged conversations from chats.json.
    Useful for reviewing what users have been asking.
    """
    import json, os
    chats_file = os.path.join(os.path.dirname(__file__), "chats.json")

    try:
        with open(chats_file, "r", encoding="utf-8") as f:
            logs = json.load(f)
        return JSONResponse(content={
            "total_conversations": len(logs),
            "conversations": logs,
        })
    except FileNotFoundError:
        return JSONResponse(content={"total_conversations": 0, "conversations": []})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read logs: {e}")


# -------------------------------------------------------
# Route 5: View All FAQs (GET)
# -------------------------------------------------------
@app.get("/faqs")
async def view_faqs():
    """
    Return all FAQ entries from data/faq.json.
    Useful for confirming what questions the bot can answer.
    """
    faqs = load_faqs()
    return JSONResponse(content={
        "total_faqs": len(faqs),
        "faqs": faqs,
    })