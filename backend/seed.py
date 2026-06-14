from faker import Faker
from database import SessionLocal, engine
from models import Base, Customer, Order
import random
from datetime import datetime, timedelta

fake = Faker('en_IN')

Base.metadata.create_all(bind=engine)

CATEGORIES = ["Apparel", "Footwear", "Accessories", "Beauty", "Home"]

def seed():
    db = SessionLocal()
    print("Seeding customers and orders...")

    customers = []
    for _ in range(200):
        c = Customer(
            name=fake.name(),
            email=fake.unique.email(),
            phone=fake.phone_number()[:15],
            city=fake.city(),
            age=random.randint(18, 60),
        )
        db.add(c)
        customers.append(c)
    db.commit()

    for c in customers:
        num_orders = random.randint(0, 12)
        total = 0
        last_date = None
        for _ in range(num_orders):
            amount = round(random.uniform(200, 8000), 2)
            ordered_at = datetime.now() - timedelta(days=random.randint(1, 365))
            o = Order(
                customer_id=c.id,
                amount=amount,
                product_category=random.choice(CATEGORIES),
                ordered_at=ordered_at,
            )
            db.add(o)
            total += amount
            if last_date is None or ordered_at > last_date:
                last_date = ordered_at
        c.total_spend = round(total, 2)
        c.order_count = num_orders
        c.last_order_date = last_date
    db.commit()
    db.close()
    print("Done seeding 200 customers.")

if __name__ == "__main__":
    seed()