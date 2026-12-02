# ResolveAI — AI Customer Support & Ticket Intelligence

A runnable local MVP of a multi-tenant customer-support SaaS platform.

## Included
- Multi-company workspaces (tenant isolation by `company_id`)
- Demo login for Admin, Agent, and Customer
- Ticket creation, listing, assignment, status updates, and replies
- ML ticket categorization using TF-IDF + Logistic Regression (trained locally on a small demo corpus)
- Sentiment scoring and rule-based priority recommendation
- Knowledge-base retrieval using TF-IDF cosine similarity
- AI response suggestion grounded in retrieved knowledge-base snippets
- SLA due-time tracking and at-risk indicators
- Admin analytics dashboard

> This is a portfolio/demo application, not a production-ready customer-support system. The demo classifier is trained on a small synthetic dataset. Replace it with a larger, reviewed dataset before making performance claims. LLM response generation is intentionally stubbed as a grounded template so the app runs without API keys.

## Requirements
- Python 3.10+
- Windows 10/11, macOS, or Linux
- Internet connection for the first dependency installation

## Windows PowerShell setup

1. Extract the ZIP.
2. Open PowerShell in the extracted `ai_support_ticket_intelligence` folder.
3. Create a virtual environment:

```powershell
py -3.13 -m venv .venv
```

If Python 3.13 is unavailable, use `py -3.12 -m venv .venv` or `python -m venv .venv`.

4. Activate it:

```powershell
.venv\\Scripts\\Activate.ps1
```

If PowerShell blocks activation, run this once in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\\Scripts\\Activate.ps1
```

5. Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

6. Start the app:

```powershell
uvicorn app.main:app --reload
```

7. Open:
- App: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Demo accounts
Select a role on the login screen or use these demo credentials:

| Role | Email | Password |
|---|---|---|
| Admin | admin@acme.demo | demo123 |
| Agent | agent@acme.demo | demo123 |
| Customer | customer@acme.demo | demo123 |

Demo authentication is intentionally simplified for local learning. Do not deploy this authentication implementation publicly.

## Suggested first walkthrough
1. Log in as Admin.
2. Review dashboard KPIs and ticket queue.
3. Open a ticket and inspect AI analysis.
4. Generate an AI response suggestion.
5. Assign a ticket to an agent and change its status.
6. Log out and log in as Customer to submit a new ticket.
7. Open `/docs` to explore the REST endpoints.

## Project structure

```text
ai_support_ticket_intelligence/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   ├── services/
│   │   ├── ml_service.py
│   │   └── rag_service.py
│   └── static/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── data/
│   └── knowledge_base.md
├── requirements.txt
└── README.md
```

## Next steps to make it production-grade
- Replace demo login with password hashing, JWT/session auth, and secure tenant membership.
- Add tests, audit logs, rate limiting, file upload validation, and database migrations.
- Use PostgreSQL and Redis/Celery for background jobs.
- Train/evaluate ML models on a representative labeled dataset; track precision, recall, F1, and confusion matrix.
- Add a real LLM provider behind a server-side adapter, with citations and human approval.
- Add WebSocket updates, email notifications, and deployment secrets management.
