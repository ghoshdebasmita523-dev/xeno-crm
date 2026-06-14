from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship
from database import Base
import uuid
from datetime import datetime
import enum

def gen_id():
    return str(uuid.uuid4())

class Customer(Base):
    __tablename__ = "customers"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String)
    email = Column(String, unique=True)
    phone = Column(String)
    city = Column(String)
    age = Column(Integer)
    total_spend = Column(Float, default=0)
    order_count = Column(Integer, default=0)
    last_order_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    orders = relationship("Order", back_populates="customer")

class Order(Base):
    __tablename__ = "orders"
    id = Column(String, primary_key=True, default=gen_id)
    customer_id = Column(String, ForeignKey("customers.id"))
    amount = Column(Float)
    product_category = Column(String)
    ordered_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("Customer", back_populates="orders")

class Segment(Base):
    __tablename__ = "segments"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String)
    description = Column(String)
    rules = Column(JSON)  # e.g. {"min_spend": 5000, "min_orders": 3}
    created_at = Column(DateTime, default=datetime.utcnow)
    campaigns = relationship("Campaign", back_populates="segment")

class CampaignStatus(str, enum.Enum):
    draft = "draft"
    running = "running"
    completed = "completed"

class Campaign(Base):
    __tablename__ = "campaigns"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String)
    segment_id = Column(String, ForeignKey("segments.id"))
    message_template = Column(String)
    channel = Column(String, default="email")  # email, sms, whatsapp
    status = Column(String, default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    segment = relationship("Segment", back_populates="campaigns")
    communications = relationship("Communication", back_populates="campaign")

class Communication(Base):
    __tablename__ = "communications"
    id = Column(String, primary_key=True, default=gen_id)
    campaign_id = Column(String, ForeignKey("campaigns.id"))
    customer_id = Column(String, ForeignKey("customers.id"))
    message = Column(String)
    channel = Column(String)
    status = Column(String, default="sent")  # sent, delivered, failed, opened, read, clicked
    sent_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    campaign = relationship("Campaign", back_populates="communications")
    customer = relationship("Customer")