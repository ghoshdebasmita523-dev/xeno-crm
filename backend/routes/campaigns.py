from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db
from models import Campaign, Communication, Segment, Customer
from routes.segments import apply_rules
from pydantic import BaseModel
import httpx, os
from datetime import datetime

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])

CHANNEL_SERVICE_URL = os.getenv("CHANNEL_SERVICE_URL", "http://localhost:8001")
CRM_RECEIPT_URL = os.getenv("CRM_RECEIPT_URL", "http://localhost:8000/api/receipts/callback")

class CampaignCreate(BaseModel):
    name: str
    segment_id: str
    message_template: str
    channel: str = "email"

async def dispatch_campaign(campaign_id: str, db_url: str):
    """Run in background — sends all comms to channel service."""
    from database import SessionLocal
    from models import Campaign, Communication, Segment, Customer
    from routes.segments import apply_rules
    db = SessionLocal()
    try:
        campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
        segment = db.query(Segment).filter(Segment.id == campaign.segment_id).first()
        members = apply_rules(db, segment.rules or {})

        async with httpx.AsyncClient() as client:
            for customer in members:
                # Personalise message
                msg = campaign.message_template.replace("{{name}}", customer.name)
                comm = Communication(
                    campaign_id=campaign.id,
                    customer_id=customer.id,
                    message=msg,
                    channel=campaign.channel,
                    status="sent",
                    sent_at=datetime.utcnow()
                )
                db.add(comm)
                db.commit()
                db.refresh(comm)

                # Call channel service
                try:
                    await client.post(f"{CHANNEL_SERVICE_URL}/send", json={
                        "comm_id": comm.id,
                        "recipient": customer.email or customer.phone,
                        "message": msg,
                        "channel": campaign.channel,
                        "callback_url": CRM_RECEIPT_URL
                    }, timeout=5)
                except Exception:
                    pass  # Channel service might be slow

        campaign.status = "completed"
        db.commit()
    finally:
        db.close()

@router.post("")
async def create_campaign(body: CampaignCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    segment = db.query(Segment).filter(Segment.id == body.segment_id).first()
    if not segment:
        raise HTTPException(404, "Segment not found")

    campaign = Campaign(
        name=body.name,
        segment_id=body.segment_id,
        message_template=body.message_template,
        channel=body.channel,
        status="running"
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)

    background_tasks.add_task(dispatch_campaign, campaign.id, "")
    return {"id": campaign.id, "name": campaign.name, "status": campaign.status}

@router.get("")
def list_campaigns(db: Session = Depends(get_db)):
    campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
    result = []
    for c in campaigns:
        comms = c.communications
        stats = {
            "total": len(comms),
            "sent": sum(1 for x in comms if x.status == "sent"),
            "delivered": sum(1 for x in comms if x.status == "delivered"),
            "opened": sum(1 for x in comms if x.status == "opened"),
            "clicked": sum(1 for x in comms if x.status == "clicked"),
            "failed": sum(1 for x in comms if x.status == "failed"),
        }
        result.append({
            "id": c.id, "name": c.name, "channel": c.channel,
            "status": c.status, "created_at": c.created_at.isoformat(),
            "stats": stats
        })
    return result

@router.get("/{campaign_id}")
def get_campaign(campaign_id: str, db: Session = Depends(get_db)):
    c = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not c:
        raise HTTPException(404, "Not found")
    comms = c.communications
    stats = {
        "total": len(comms), "sent": 0, "delivered": 0,
        "opened": 0, "clicked": 0, "failed": 0
    }
    for x in comms:
        if x.status in stats:
            stats[x.status] += 1
    return {
        "id": c.id, "name": c.name, "message_template": c.message_template,
        "channel": c.channel, "status": c.status,
        "created_at": c.created_at.isoformat(), "stats": stats
    }