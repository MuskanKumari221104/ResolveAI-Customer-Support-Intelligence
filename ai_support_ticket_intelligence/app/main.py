from datetime import datetime, timedelta
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func
from .database import Base, engine, get_db
from .models import Company, User, Ticket, Reply
from .schemas import LoginRequest, TicketCreate, TicketUpdate, ReplyCreate
from .services.ml_service import analyze_ticket
from .services.rag_service import suggest_reply

Base.metadata.create_all(bind=engine)
app = FastAPI(title="ResolveAI — Customer Support Intelligence", version="1.0.0",
              description="Portfolio MVP: multi-tenant ticketing, ML triage, knowledge retrieval and analytics.")

STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")

def seed(db: Session):
    company = db.query(Company).filter_by(name="Acme Commerce").first()
    if not company:
        company = Company(name="Acme Commerce")
        db.add(company); db.commit(); db.refresh(company)
    demo_users = [
        ("Olivia Admin", "admin@acme.demo", "Admin"),
        ("Noah Agent", "agent@acme.demo", "Agent"),
        ("Ava Customer", "customer@acme.demo", "Customer"),
        ("Liam Agent", "liam@acme.demo", "Agent"),
    ]
    users = {}
    for name, email, role in demo_users:
        u = db.query(User).filter_by(email=email).first()
        if not u:
            u = User(company_id=company.id, name=name, email=email, role=role, password="demo123")
            db.add(u); db.commit(); db.refresh(u)
        users[email] = u
    if db.query(Ticket).count() == 0:
        samples = [
            ("Delayed laptop delivery", "My laptop order has not arrived and tracking has not updated for three days. Please help.", "Delivery", "Negative", "High", "Open", "customer@acme.demo", "agent@acme.demo", 1),
            ("Duplicate payment", "I was charged twice for the same order. Please investigate this urgent billing issue.", "Billing", "Negative", "Critical", "In Progress", "customer@acme.demo", "liam@acme.demo", 2),
            ("Password reset help", "I cannot sign in to my account. Can you help me reset my password?", "Account", "Neutral", "Medium", "Resolved", "customer@acme.demo", "agent@acme.demo", 3),
            ("Damaged product received", "The package arrived but the product is damaged. I would like to return it.", "Returns", "Negative", "High", "Open", "customer@acme.demo", None, 4),
        ]
        for subject, msg, cat, sent, pri, status, cust, agent, hours in samples:
            db.add(Ticket(company_id=company.id, customer_id=users[cust].id,
                          assigned_to=users[agent].id if agent else None, subject=subject, message=msg,
                          category=cat, sentiment=sent, priority=pri, status=status,
                          sla_due=datetime.utcnow()+timedelta(hours=hours)))
        db.commit()

@app.on_event("startup")
def startup():
    db = next(get_db())
    try: seed(db)
    finally: db.close()

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "service": "ResolveAI"}

def get_user(x_user_id: int | None, db: Session):
    if not x_user_id:
        raise HTTPException(401, "Please log in first.")
    user = db.query(User).filter(User.id == x_user_id).first()
    if not user:
        raise HTTPException(401, "Session not found. Please log in again.")
    return user

@app.post("/api/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == payload.email.lower(),
                                 User.password == payload.password).first()
    if not user:
        raise HTTPException(401, "Incorrect demo email or password.")
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role,
            "company_id": user.company_id, "company": db.query(Company).filter(Company.id == user.company_id).first().name}

@app.get("/api/users")
def users(x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    return [{"id": u.id, "name": u.name, "role": u.role} for u in
            db.query(User).filter(User.company_id == user.company_id, User.role == "Agent").all()]

def ticket_dict(t, db):
    customer = db.query(User).filter(User.id == t.customer_id).first()
    agent = db.query(User).filter(User.id == t.assigned_to).first() if t.assigned_to else None
    return {"id": t.id, "subject": t.subject, "message": t.message, "category": t.category,
            "sentiment": t.sentiment, "priority": t.priority, "status": t.status,
            "customer": customer.name if customer else "Customer",
            "customer_id": t.customer_id, "assigned_to": t.assigned_to,
            "agent": agent.name if agent else "Unassigned",
            "sla_due": t.sla_due.isoformat(), "created_at": t.created_at.isoformat(),
            "sla_at_risk": t.sla_due < datetime.utcnow() + timedelta(minutes=30) and t.status != "Resolved"}

@app.get("/api/tickets")
def list_tickets(x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    q = db.query(Ticket).filter(Ticket.company_id == user.company_id)
    if user.role == "Customer":
        q = q.filter(Ticket.customer_id == user.id)
    elif user.role == "Agent":
        q = q.filter((Ticket.assigned_to == user.id) | (Ticket.assigned_to == None))
    return [ticket_dict(t, db) for t in q.order_by(Ticket.created_at.desc()).all()]

@app.post("/api/tickets")
def create_ticket(payload: TicketCreate, x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    result = analyze_ticket(payload.subject + ". " + payload.message)
    priority = result["priority"] if payload.priority == "Auto" else payload.priority
    ticket = Ticket(company_id=user.company_id, customer_id=user.id, subject=payload.subject,
                    message=payload.message, category=result["category"], sentiment=result["sentiment"],
                    priority=priority or result["priority"],
                    sla_due=datetime.utcnow()+timedelta(hours={"Critical":1,"High":4,"Medium":12,"Low":24}.get(priority, 12)))
    db.add(ticket); db.commit(); db.refresh(ticket)
    return ticket_dict(ticket, db)

@app.get("/api/tickets/{ticket_id}")
def get_ticket(ticket_id: int, x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    t = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.company_id == user.company_id).first()
    if not t: raise HTTPException(404, "Ticket not found.")
    if user.role == "Customer" and t.customer_id != user.id: raise HTTPException(403, "Not your ticket.")
    return ticket_dict(t, db)

@app.patch("/api/tickets/{ticket_id}")
def update_ticket(ticket_id: int, payload: TicketUpdate, x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    if user.role == "Customer": raise HTTPException(403, "Only staff can update ticket workflow.")
    t = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.company_id == user.company_id).first()
    if not t: raise HTTPException(404, "Ticket not found.")
    if payload.status:
        if payload.status not in ["Open", "In Progress", "Waiting on Customer", "Resolved"]:
            raise HTTPException(400, "Invalid status.")
        t.status = payload.status
    if payload.assigned_to is not None:
        agent = db.query(User).filter(User.id == payload.assigned_to, User.company_id == user.company_id, User.role == "Agent").first()
        if not agent: raise HTTPException(400, "Choose an agent from your company.")
        t.assigned_to = agent.id
    db.commit(); db.refresh(t)
    return ticket_dict(t, db)

@app.post("/api/tickets/{ticket_id}/reply")
def add_reply(ticket_id: int, payload: ReplyCreate, x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    t = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.company_id == user.company_id).first()
    if not t: raise HTTPException(404, "Ticket not found.")
    if user.role == "Customer" and t.customer_id != user.id: raise HTTPException(403, "Not your ticket.")
    reply = Reply(ticket_id=t.id, user_id=user.id, body=payload.body)
    db.add(reply); db.commit(); db.refresh(reply)
    return {"id": reply.id, "author": user.name, "body": reply.body, "created_at": reply.created_at.isoformat()}

@app.get("/api/tickets/{ticket_id}/replies")
def replies(ticket_id: int, x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    t = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.company_id == user.company_id).first()
    if not t: raise HTTPException(404, "Ticket not found.")
    if user.role == "Customer" and t.customer_id != user.id: raise HTTPException(403, "Not your ticket.")
    rows = db.query(Reply).filter(Reply.ticket_id == ticket_id).order_by(Reply.created_at.asc()).all()
    return [{"id": r.id, "author": db.query(User).filter(User.id == r.user_id).first().name, "body": r.body,
             "created_at": r.created_at.isoformat()} for r in rows]

@app.get("/api/tickets/{ticket_id}/ai")
def ticket_ai(ticket_id: int, x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    t = db.query(Ticket).filter(Ticket.id == ticket_id, Ticket.company_id == user.company_id).first()
    if not t: raise HTTPException(404, "Ticket not found.")
    if user.role == "Customer" and t.customer_id != user.id: raise HTTPException(403, "Not your ticket.")
    analysis = analyze_ticket(t.subject + ". " + t.message)
    return {**analysis, **suggest_reply(t.subject + ". " + t.message)}

@app.get("/api/analytics")
def analytics(x_user_id: int | None = Header(default=None), db: Session = Depends(get_db)):
    user = get_user(x_user_id, db)
    q = db.query(Ticket).filter(Ticket.company_id == user.company_id)
    if user.role == "Customer": q = q.filter(Ticket.customer_id == user.id)
    tickets = q.all()
    total = len(tickets)
    by_status = {s: sum(t.status == s for t in tickets) for s in ["Open","In Progress","Waiting on Customer","Resolved"]}
    by_category = {}
    for t in tickets: by_category[t.category] = by_category.get(t.category, 0) + 1
    high_risk = sum(t.sla_due < datetime.utcnow() + timedelta(minutes=30) and t.status != "Resolved" for t in tickets)
    return {"total": total, "open": sum(t.status != "Resolved" for t in tickets),
            "resolved": by_status["Resolved"], "sla_at_risk": high_risk,
            "by_status": by_status, "by_category": by_category}
