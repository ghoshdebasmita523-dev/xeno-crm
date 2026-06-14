from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Customer

router = APIRouter(prefix="/api/customers", tags=["customers"])

@router.get("")
def list_customers(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    customers = db.query(Customer).offset(skip).limit(limit).all()
    total = db.query(Customer).count()
    return {"total": total, "customers": [
        {
            "id": c.id, "name": c.name, "email": c.email, "phone": c.phone,
            "city": c.city, "age": c.age, "total_spend": c.total_spend,
            "order_count": c.order_count,
            "last_order_date": c.last_order_date.isoformat() if c.last_order_date else None
        } for c in customers
    ]}

@router.get("/stats")
def customer_stats(db: Session = Depends(get_db)):
    from sqlalchemy import func
    total = db.query(Customer).count()
    avg_spend = db.query(func.avg(Customer.total_spend)).scalar() or 0
    total_revenue = db.query(func.sum(Customer.total_spend)).scalar() or 0
    return {
        "total_customers": total,
        "avg_spend": round(avg_spend, 2),
        "total_revenue": round(total_revenue, 2)
    }