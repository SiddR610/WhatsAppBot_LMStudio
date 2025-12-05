from db import SessionLocal, Message, init_db
import json
from flask import Flask, request, abort
from twilio.twiml.messaging_response import MessagingResponse
import os
from dotenv import load_dotenv
from lm_client import lm_chat
from twilio.rest import Client

init_db()
load_dotenv()

app = Flask(__name__)

TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")
ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")

if not ACCOUNT_SID or not AUTH_TOKEN or not TWILIO_WHATSAPP_NUMBER:
    raise Exception("Twilio environment variables are not fully set.")

twilio_client = Client(ACCOUNT_SID, AUTH_TOKEN)

@app.route("/webhook", methods=["POST"])
def webhook():
    incoming_msg = request.values.get("Body", "").strip()
    from_number = request.values.get("From")
    to_number = request.values.get("To")
    wa_id = request.values.get("WaId")
    message_sid = request.values.get("MessageSid")

    print("=" * 50)
    print(f"📱 FROM: {from_number}")
    print(f"💬 MSG: '{incoming_msg}'")

    # --- DB: log incoming message ---
    session = SessionLocal()
    try:
        incoming = Message(
            wa_id=wa_id,
            from_number=from_number,
            to_number=to_number,
            direction="in",
            body=incoming_msg,
            message_sid=message_sid,
            raw_payload=json.dumps(dict(request.values)),
        )
        session.add(incoming)
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"DB error (incoming): {e}")
    # do not close yet if you want to reuse, or create a new one later

    if not incoming_msg or not from_number:
        session.close()
        return "OK", 200

    # Build messages for LM Studio
    messages = [
        {"role": "system", "content": "You are a helpful WhatsApp AI. Reply in UNDER 400 characters MAX. Be concise."},
        {"role": "user", "content": incoming_msg}
    ]

    print("🚀 Calling LM Studio...")
    reply_text = lm_chat(messages)

    MAX_LEN = 500
    if len(reply_text) > MAX_LEN:
        reply_text = reply_text[:MAX_LEN] + "..."

    print(f"📤 FINAL REPLY ({len(reply_text)} chars): {reply_text}")

    # --- DB: log outgoing message ---
    try:
        outgoing = Message(
            wa_id=wa_id,
            from_number=to_number,   # from your Twilio number
            to_number=from_number,   # user
            direction="out",
            body=reply_text,
            message_sid=None,        # Twilio assigns one, but we don't have it here
        )
        session.add(outgoing)
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"DB error (outgoing): {e}")
    finally:
        session.close()

    resp = MessagingResponse()
    msg = resp.message()
    msg.body(reply_text)

    print("✅ TwiML response prepared and sent")
    print("-" * 50)
    return str(resp)




if __name__ == "__main__":
    app.run(port=5000, debug=True)
