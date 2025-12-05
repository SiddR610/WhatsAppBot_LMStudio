# WhatsApp + Local LM Studio Bot

Local AI chatbot on WhatsApp powered by **LM Studio** + **Twilio**.

## Features
- 💬 WhatsApp webhook handler (Twilio Sandbox)
- 🤖 OpenAI-compatible LM Studio API integration
- 💾 SQLite conversation logging
- 📏 500-char WhatsApp limit handling
- 🐛 Full debug logging

## Quick Start
1. Clone
git clone https://github.com/YOUR_USERNAME/whatsapp-lm-bot.git
cd whatsapp-lm-bot

2. Install
pip install -r requirements.txt

3. Setup .env (get from Twilio Console)
cp .env.example .env # Create your own .env

4. Run (3 terminals needed)
Term1: lms server start (LM Studio)
Term2: python app.py
Term3: ngrok http 5000 → paste webhook URL to Twilio

## Architecture
WhatsApp → Twilio → ngrok → Flask → LM Studio → Reply
↓
SQLite (logs)
