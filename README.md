# StaySpace (Yadav Stays)

StaySpace is a rental-property management project for browsing available rooms and managing leases, rent, maintenance, and tenant requests. It combines a React frontend with a FastAPI backend.

**[Open the free demo](https://stayspace-stage-web.onrender.com/)**

The demo runs from the staging branch and may differ from `main`. Use fictional information only: the free demo database and uploads can be erased on restart or redeployment, and the service can take a minute to wake up. No real tenant, identity, or financial information should be entered.

## What it does

- Lets visitors browse available units and rank them using a budget and amenity preferences.
- Provides owner and staff workflows for properties, leases, invoices, maintenance, and complaints.
- Provides a tenant portal for rental information, requests, and documents.
- Uses automated classification and rule-based recommendations to support—not replace—human decisions. Models and examples are not validated for real financial or housing decisions.

The demo includes self-service sign-up; the current `main` branch uses invitation-based onboarding. Payment recording is manual; the project is not an online payment processor.

## Project status

This is a work in progress, not a production-ready system. Further work is needed on authorization across all endpoints, account recovery, durable storage and backups, financial integrity, and operational security. Do not use the demo to operate a real rental business or store sensitive information.

## Technology

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, and React Query
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, and Alembic
- **Data:** SQLite for local development; PostgreSQL is supported by the backend

## Run locally

Use a disposable development database and fictional data. Python 3.12, Node.js, and npm are required.

### Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=sqlite:///./local-dev.db
alembic upgrade head
uvicorn app.main:app --reload
```

The API listens on port `8000`. Its interactive API documentation is available at `/docs` on the local API server. For Windows, activate the environment with `.venv\Scripts\activate` and set `DATABASE_URL` using your shell's syntax.

### Frontend

The current `main` branch hard-codes the deployed API address in `frontend/src/api/client.ts`. **Before using the frontend locally**, change `API_BASE_URL` in your local working copy to `http://localhost:8000`; otherwise it can send requests to the deployed service. Do not commit that local-only change.

```bash
cd frontend
npm ci
npm run dev
```

Open the local address printed by Vite. The database starts empty. The seed script creates publicly known demonstration credentials and must never be used with public or real-data deployments.

## Tests

With the backend virtual environment active:

```bash
cd backend
pytest -q
```

The frontend production build can be checked with `npm run build` from `frontend`.

## Repository layout

```text
backend/app/       API routes, models, schemas, and services
backend/alembic/   Database migrations
backend/tests/     Backend tests
frontend/src/      React application
ARCHITECTURE.md    Architecture notes and roadmap
```

## Security and deployment

Never commit credentials, tenant documents, database files, or production secrets. Use separate configuration and data for local, staging, and production environments. Review the migration and backup plan before any live release; a successful demo deployment alone does not establish that the application is safe for real data.
