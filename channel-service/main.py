from fastapi import FastAPI
from pydantic import BaseModel
import asyncio, random, httpx

app = FastAPI(title="Xeno Channel Service (Stub)")

LIFECYCLE = ["delivered", "opened", "clicked"]
# 10% of messages fail
FAIL_RATE = 0.10

class SendRequest(BaseModel):
    comm_id: str
    recipient: str
    message: str
    channel: str
    callback_url: str

async def simulate_delivery(comm_id: str, callback_url: str):
    await asyncio.sleep(random.uniform(0.5, 3))  # simulate network delay

    if random.random() < FAIL_RATE:
        async with httpx.AsyncClient() as client:
            await client.post(callback_url, json={"comm_id": comm_id, "status": "failed"})
        return

    # Progressive delivery simulation
    statuses = ["delivered"]
    if random.random() > 0.3:
        statuses.append("opened")
    if random.random() > 0.6:
        statuses.append("clicked")

    async with httpx.AsyncClient() as client:
        for status in statuses:
            await asyncio.sleep(random.uniform(0.5, 2))
            try:
                await client.post(callback_url, json={"comm_id": comm_id, "status": status})
            except Exception:
                pass

@app.post("/send")
async def send_message(req: SendRequest):
    asyncio.create_task(simulate_delivery(req.comm_id, req.callback_url))
    return {"accepted": True, "comm_id": req.comm_id}

@app.get("/")
def root():
    return {"status": "Channel service running"}