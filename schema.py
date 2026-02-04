from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class QueueCreate(BaseModel):
    user_id: str
    service_type: str

class QueueResponse(BaseModel):
    id: int
    user_id: str
    service_type: str
    status: str
    position: int
    created_at: datetime
    estimated_wait_minutes: float
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class WaitTimeResponse(BaseModel):
    service_type: str
    waiting_count: int
    estimated_wait_minutes: float
    updated_at: datetime