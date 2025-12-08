from db import SessionLocal, Message, init_db, get_user_history, get_user_stats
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
    wa_id = request.values.get("WaId") or from_number.replace("whatsapp:", "")
    message_sid = request.values.get("MessageSid")

    print("=" * 60)
    print(f"📱 FROM: {from_number} | WA_ID: {wa_id}")
    print(f"💬 MSG: '{incoming_msg}'")

    # --- DB: Log incoming ---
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
        print(f"💾 Incoming message #{incoming.id} saved")
    except Exception as e:
        session.rollback()
        print(f"DB error (incoming): {e}")

    if not incoming_msg:
        session.close()
        return "OK", 200

    # 🔥 MAGIC: Load conversation HISTORY from DB
    print("🧠 Loading conversation memory...")
    chat_history = get_user_history(wa_id, limit=10)  # Last 10 exchanges
    
    # Add current message to history
    chat_history.append({"role": "user", "content": incoming_msg})
    
    # Instruct model about conversation context
    system_prompt = """You are a helpful WhatsApp AI. You have full conversation history.
Keep replies under 400 characters. Be concise but reference past context when relevant."""
    
    messages = [{"role": "system", "content": system_prompt}] + chat_history[-20:]  # Last 10 exchanges max

    print(f"📚 History length: {len(chat_history)} messages")

    # Call LM Studio with FULL CONTEXT
    print("🚀 Calling LM Studio with memory...")
    reply_text = lm_chat(messages)

    # Truncate for WhatsApp
    MAX_LEN = 500
    if len(reply_text) > MAX_LEN:
        reply_text = reply_text[:MAX_LEN] + "..."

    print(f"🤖 REPLY ({len(reply_text)} chars): {reply_text[:100]}...")

    # --- DB: Log outgoing ---
    try:
        outgoing = Message(
            wa_id=wa_id,
            from_number=to_number,
            to_number=from_number,
            direction="out",
            body=reply_text,
        )
        session.add(outgoing)
        session.commit()
        print(f"💾 Outgoing message #{outgoing.id} saved")
    except Exception as e:
        session.rollback()
        print(f"DB error (outgoing): {e}")
    finally:
        session.close()

    # Send TwiML response
    resp = MessagingResponse()
    msg = resp.message()
    msg.body(reply_text)
    
    print("✅ Memory-powered response sent!")
    print("-" * 60)
    return str(resp)





if __name__ == "__main__":
    app.run(port=5000, debug=True)
