import os
import datetime as dt
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

DB_URL = os.getenv("CHAT_DB_URL", "sqlite:///chat_history.db")

engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    wa_id = Column(String(32), index=True)          # e.g. 917400488545
    from_number = Column(String(32))                # whatsapp:+9174...
    to_number = Column(String(32))                  # whatsapp:+1415...
    direction = Column(String(8))                   # "in" or "out"
    body = Column(Text)
    message_sid = Column(String(64), index=True, nullable=True)
    timestamp = Column(DateTime, default=dt.datetime.utcnow)
    raw_payload = Column(Text, nullable=True)       # JSON/form dump if needed

def init_db():
    Base.metadata.create_all(bind=engine)

