from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from typing import List, Dict
import datetime as dt
import os

DB_URL = os.getenv("CHAT_DB_URL", "sqlite:///chat_history.db")

engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    wa_id = Column(String(32), index=True)
    from_number = Column(String(32))
    to_number = Column(String(32))
    direction = Column(String(8))      # "in" / "out"
    body = Column(Text)
    message_sid = Column(String(64), index=True, nullable=True)
    timestamp = Column(DateTime, default=dt.datetime.utcnow)
    raw_payload = Column(Text, nullable=True)

# ✅ RIGHT PLACE: functions defined at module level, not inside the class

def get_user_history(wa_id: str, limit: int = 10) -> List[Dict[str, str]]:
    """Get recent conversation history for a user."""
    session = SessionLocal()
    try:
        messages = (session.query(Message)
                   .filter(Message.wa_id == wa_id)
                   .order_by(Message.timestamp.asc())
                   .limit(limit * 2)
                   .all())
        chat_history = []
        for msg in messages:
            role = "user" if msg.direction == "in" else "assistant"
            chat_history.append({
                "role": role,
                "content": msg.body[:1000]
            })
        return chat_history
    finally:
        session.close()

def get_user_stats(wa_id: str) -> Dict:
    """Get conversation stats for user."""
    session = SessionLocal()
    try:
        result = (session.query(
            Message.timestamp,
            Message.direction,
            Message.body
        ).filter(Message.wa_id == wa_id)
         .order_by(Message.timestamp.desc())
         .limit(5).all())
        return {
            "recent_messages": len(result),
            "last_message": result[0].timestamp if result else None
        }
    finally:
        session.close()

def init_db():
    Base.metadata.create_all(bind=engine)
