from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import time
from datetime import datetime

from database import get_db, engine
from models import Base, QueueEntry, ServiceLog
from schema import QueueCreate, QueueResponse, WaitTimeResponse

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Smart Queue Management System")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory cache for moving averages
wait_time_cache = {}
MOVING_AVG_WINDOW = 10

def calculate_moving_average(service_type: str, db: Session) -> float:
    """Calculate moving average wait time for a service type"""
    recent_logs = db.query(ServiceLog).filter(
        ServiceLog.service_type == service_type
    ).order_by(ServiceLog.created_at.desc()).limit(MOVING_AVG_WINDOW).all()
    
    if not recent_logs:
        return 5.0  # Default 5 minutes
    
    total_wait = sum(log.actual_wait_minutes for log in recent_logs)
    return total_wait / len(recent_logs)

@app.post("/queue", response_model=QueueResponse)
async def join_queue(queue_data: QueueCreate, db: Session = Depends(get_db)):
    """Join the queue"""
    # Create queue entry
    queue_entry = QueueEntry(
        user_id=queue_data.user_id,
        service_type=queue_data.service_type,
        status="waiting",
        position=0
    )
    
    # Calculate position
    waiting_count = db.query(QueueEntry).filter(
        QueueEntry.service_type == queue_data.service_type,
        QueueEntry.status == "waiting"
    ).count()
    queue_entry.position = waiting_count + 1
    
    # Calculate estimated wait time
    avg_time = calculate_moving_average(queue_data.service_type, db)
    estimated_wait = avg_time * queue_entry.position
    
    db.add(queue_entry)
    db.commit()
    db.refresh(queue_entry)
    
    return {
        **queue_entry.__dict__,
        "estimated_wait_minutes": round(estimated_wait, 1)
    }

@app.get("/queue/{service_type}/wait-time", response_model=WaitTimeResponse)
async def get_wait_time(service_type: str, db: Session = Depends(get_db)):
    """Get current estimated wait time"""
    waiting_count = db.query(QueueEntry).filter(
        QueueEntry.service_type == service_type,
        QueueEntry.status == "waiting"
    ).count()
    
    avg_time = calculate_moving_average(service_type, db)
    estimated_wait = avg_time * max(1, waiting_count)
    
    return {
        "service_type": service_type,
        "waiting_count": waiting_count,
        "estimated_wait_minutes": round(estimated_wait, 1),
        "updated_at": datetime.now()
    }

@app.post("/queue/{entry_id}/complete")
async def complete_service(entry_id: int, actual_wait: float, db: Session = Depends(get_db)):
    """Mark service as complete and log wait time"""
    entry = db.query(QueueEntry).filter(QueueEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    # Update entry
    entry.status = "completed"
    entry.completed_at = datetime.now()
    
    # Log wait time for moving average
    service_log = ServiceLog(
        service_type=entry.service_type,
        actual_wait_minutes=actual_wait
    )
    
    db.add(service_log)
    db.commit()
    
    # Update positions for remaining in queue
    waiting_entries = db.query(QueueEntry).filter(
        QueueEntry.service_type == entry.service_type,
        QueueEntry.status == "waiting"
    ).order_by(QueueEntry.created_at).all()
    
    for idx, wait_entry in enumerate(waiting_entries, 1):
        wait_entry.position = idx
    
    db.commit()
    
    return {"message": "Service completed", "entry_id": entry_id}

@app.get("/queue/{service_type}/status", response_model=List[QueueResponse])
async def get_queue_status(service_type: str, db: Session = Depends(get_db)):
    """Get current queue status with wait estimates"""
    entries = db.query(QueueEntry).filter(
        QueueEntry.service_type == service_type,
        QueueEntry.status == "waiting"
    ).order_by(QueueEntry.position).all()
    
    avg_time = calculate_moving_average(service_type, db)
    
    response = []
    for entry in entries:
        estimated_wait = avg_time * entry.position
        response.append({
            **entry.__dict__,
            "estimated_wait_minutes": round(estimated_wait, 1)
        })
    
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)