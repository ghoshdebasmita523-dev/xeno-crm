from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import and_
from database import get_db
from models import Segment, Customer
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/segments", tags=["segments"])

class SegmentCreate(BaseModel):
    name: str
    description: str
    rules: dict  # e.g. {"min_spend": 1000, "max_spend": 50000, "min_orders": 2, "inactive_days": 90, "city": "Mumbai"}

def apply_rules(db, rules: dict):
    q = db.query(Customer)
    if "min_spend" in rules:
        q = q.filter(Customer.total_spend >= rules["min_spend"])
    if "max_spend" in rules:
        q = q.filter(Customer.total_spend <= rules["max_spend"])
    if "min_orders" in rules:
        q = q.filter(Customer.order_count >= rules["min_orders"])
    if "max_orders" in rules:
        q = q.filter(Customer.order_count <= rules["max_orders"])
    if "min_age" in rules:
        q = q.filter(Customer.age >= rules["min_age"])
    if "max_age" in rules:
        q = q.filter(Customer.age <= rules["max_age"])
    if "city" in rules:
        q = q.filter(Customer.city.ilike(f"%{rules['city']}%"))
    if "inactive_days" in rules:
        cutoff = datetime.utcnow() - timedelta(days=rules["inactive_days"])
        q = q.filter(Customer.last_order_date <= cutoff)
    if "never_ordered" in rules and rules["never_ordered"]:
        q = q.filter(Customer.order_count == 0)
    return q.all()

@router.post("")
def create_segment(body: SegmentCreate, db: Session = Depends(get_db)):
    members = apply_rules(db, body.rules)
    s = Segment(name=body.name, description=body.description, rules=body.rules)
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "name": s.name, "description": s.description,
            "rules": s.rules, "member_count": len(members)}

@router.get("")
def list_segments(db: Session = Depends(get_db)):
    segments = db.query(Segment).all()
    result = []
    for s in segments:
        count = len(apply_rules(db, s.rules or {}))
        result.append({
            "id": s.id, "name": s.name, "description": s.description,
            "rules": s.rules, "member_count": count,
            "created_at": s.created_at.isoformat()
        })
    return result

@router.get("/{segment_id}/members")
def segment_members(segment_id: str, db: Session = Depends(get_db)):
    s = db.query(Segment).filter(Segment.id == segment_id).first()
    if not s:
        raise HTTPException(404, "Segment not found")
    members = apply_rules(db, s.rules or {})
    return {"segment": s.name, "count": len(members),
            "members": [{"id": c.id, "name": c.name, "email": c.email,
                         "total_spend": c.total_spend, "order_count": c.order_count} for c in members[:100]]}