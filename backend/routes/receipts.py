from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Communication
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/receipts", tags=["receipts"])

class ReceiptCallback(BaseModel):
    comm_id: str
    status: str

@router.post("/callback")
def receive_callback(body: ReceiptCallback, db: Session = Depends(get_db)):
    comm = db.query(Communication).filter(Communication.id == body.comm_id).first()
    if comm:
        STATUS_RANK = {"sent": 0, "delivered": 1, "failed": 1, "opened": 2, "read": 3, "clicked": 4}
        current_rank = STATUS_RANK.get(comm.status, 0)
        new_rank = STATUS_RANK.get(body.status, 0)
        if new_rank >= current_rank:
            comm.status = body.status
            comm.updated_at = datetime.utcnow()
            db.commit()
    return {"ok": True}