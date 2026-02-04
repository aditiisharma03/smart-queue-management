from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class QueueEntry(Base):
    __tablename__ = "queue_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    service_type = Column(String, index=True)  # e.g., "consultation", "checkout"
    status = Column(String, default="waiting")  # waiting, completed, cancelled
    position = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime, nullable=True)

class ServiceLog(Base):
    __tablename__ = "service_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    service_type = Column(String, index=True)
    actual_wait_minutes = Column(Float)
    created_at = Column(DateTime, default=datetime.now)