from groq import Groq
import json
import os
import requests
from database import SessionLocal
from routes.segments import apply_rules
from models import Segment, Campaign, Customer, Communication
from sqlalchemy import func
from datetime import datetime

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def execute_tool(tool_name, tool_input):
    db = SessionLocal()
    try:
        if tool_name == "get_customer_stats":
            total = db.query(Customer).count()
            avg = db.query(func.avg(Customer.total_spend)).scalar() or 0
            revenue = db.query(func.sum(Customer.total_spend)).scalar() or 0
            return {"total_customers": total, "avg_spend": round(avg, 2), "total_revenue": round(revenue, 2)}

        elif tool_name == "preview_segment":
            members = apply_rules(db, tool_input.get("rules", {}))
            return {"matching_customers": len(members)}

        elif tool_name == "create_segment":
            members = apply_rules(db, tool_input.get("rules", {}))
            s = Segment(name=tool_input["name"], description=tool_input["description"], rules=tool_input["rules"])
            db.add(s)
            db.commit()
            db.refresh(s)
            return {"id": s.id, "name": s.name, "member_count": len(members)}

        elif tool_name == "list_segments":
            segments = db.query(Segment).all()
            return [{"id": s.id, "name": s.name, "member_count": len(apply_rules(db, s.rules or {}))} for s in segments]

        elif tool_name == "create_campaign":
            segment = db.query(Segment).filter(Segment.id == tool_input["segment_id"]).first()
            if not segment:
                return {"error": "Segment not found"}
            campaign = Campaign(
                name=tool_input["name"],
                segment_id=tool_input["segment_id"],
                message_template=tool_input["message_template"],
                channel=tool_input.get("channel", "email"),
                status="running"
            )
            db.add(campaign)
            db.commit()
            db.refresh(campaign)
            members = apply_rules(db, segment.rules or {})
            CHANNEL_URL = os.getenv("CHANNEL_SERVICE_URL", "http://localhost:8001")
            CRM_RECEIPT = os.getenv("CRM_RECEIPT_URL", "http://localhost:8000/api/receipts/callback")
            for customer in members:
                msg = tool_input["message_template"].replace("{{name}}", customer.name)
                comm = Communication(
                    campaign_id=campaign.id, customer_id=customer.id,
                    message=msg, channel=campaign.channel,
                    status="sent", sent_at=datetime.utcnow()
                )
                db.add(comm)
                db.commit()
                db.refresh(comm)
                try:
                    requests.post(f"{CHANNEL_URL}/send", json={
                        "comm_id": comm.id, "recipient": customer.email,
                        "message": msg, "channel": campaign.channel,
                        "callback_url": CRM_RECEIPT
                    }, timeout=3)
                except:
                    pass
            campaign.status = "completed"
            db.commit()
            return {"id": campaign.id, "name": campaign.name, "sent_to": len(members), "status": "launched"}

        elif tool_name == "list_campaigns":
            campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()
            result = []
            for c in campaigns:
                comms = c.communications
                result.append({
                    "id": c.id, "name": c.name, "channel": c.channel, "status": c.status,
                    "stats": {
                        "total": len(comms),
                        "delivered": sum(1 for x in comms if x.status == "delivered"),
                        "opened": sum(1 for x in comms if x.status == "opened"),
                        "clicked": sum(1 for x in comms if x.status == "clicked"),
                        "failed": sum(1 for x in comms if x.status == "failed"),
                    }
                })
            return result
        return {"error": "Unknown tool"}
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer_stats",
            "description": "Get total customers, average spend, total revenue",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "preview_segment",
            "description": "Preview how many customers match given rules before creating segment",
            "parameters": {
                "type": "object",
                "properties": {
                    "rules": {"type": "object", "description": "Filter rules e.g. min_spend, max_spend, min_orders, inactive_days, city"}
                },
                "required": ["rules"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_segment",
            "description": "Create a customer segment with filtering rules",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "rules": {"type": "object"}
                },
                "required": ["name", "description", "rules"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_segments",
            "description": "List all existing segments",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_campaign",
            "description": "Create and launch a campaign. Use {{name}} in message for personalisation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "segment_id": {"type": "string"},
                    "message_template": {"type": "string"},
                    "channel": {"type": "string", "enum": ["email", "sms", "whatsapp"]}
                },
                "required": ["name", "segment_id", "message_template", "channel"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_campaigns",
            "description": "List all campaigns with performance stats",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    }
]

SYSTEM = """You are an AI marketing assistant for a D2C brand CRM. You help marketers:
- Understand their customer base
- Create smart segments based on behavior (spending, orders, inactivity, city, age)
- Launch personalised campaigns on email, SMS, or WhatsApp
- Analyse campaign performance

Be conversational and proactive. Always preview segment size before creating. Use {{name}} for personalisation in messages."""

def run_agent(conversation_history: list) -> dict:
    try:
        messages = [{"role": "system", "content": SYSTEM}]
        for msg in conversation_history:
            messages.append({"role": msg["role"], "content": msg["content"]})

        actions_taken = []

        for _ in range(5):
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=1000
            )

            msg = response.choices[0].message

            if msg.tool_calls:
                messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
                    {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in msg.tool_calls
                ]})

                for tc in msg.tool_calls:
                    tool_name = tc.function.name
                    try:
                        tool_args = json.loads(tc.function.arguments)
                    except:
                        tool_args = {}
                    result = execute_tool(tool_name, tool_args)
                    actions_taken.append({"tool": tool_name, "input": tool_args, "result": result})
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result)
                    })
            else:
                text = msg.content or "Done!"
                new_history = conversation_history + [{"role": "assistant", "content": text}]
                return {"message": text, "actions_taken": actions_taken, "messages": new_history}

        return {"message": "Request processed!", "actions_taken": actions_taken, "messages": conversation_history}

    except Exception as e:
        return {"message": f"Error: {str(e)}", "actions_taken": [], "messages": conversation_history}