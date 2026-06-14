from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine, get_db
import models
from routes import customers, segments, campaigns, receipts
from pydantic import BaseModel
from typing import List
import ai_agent

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Xeno Mini CRM")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(customers.router)
app.include_router(segments.router)
app.include_router(campaigns.router)
app.include_router(receipts.router)

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]

@app.post("/api/chat")
def chat(req: ChatRequest):
    history = [{"role": m.role, "content": m.content} for m in req.messages]
    result = ai_agent.run_agent(history)
    return {
        "reply": result["message"],
        "actions_taken": result["actions_taken"],
        "messages": result["messages"]
    }

@app.get("/")
def root():
    return {"status": "Xeno Mini CRM running"}