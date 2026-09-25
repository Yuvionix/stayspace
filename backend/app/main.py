from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings, validate_runtime_settings
from app.db.database import engine
from app.routers import (
    auth, users, complaints, community, assistant, documents, payment_details,
    properties, units, leases, rent, deposits, maintenance, invitations, organizations, tenant_profiles, notifications,
)

validate_runtime_settings()

app = FastAPI(title="Yadav Property & Rental Platform API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(complaints.router)
app.include_router(community.router)
app.include_router(assistant.router)
app.include_router(documents.router)
app.include_router(payment_details.router)
app.include_router(properties.router)
app.include_router(units.router)
app.include_router(leases.router)
app.include_router(rent.router)
app.include_router(deposits.router)
app.include_router(maintenance.router)
app.include_router(invitations.router)
app.include_router(organizations.router)
app.include_router(tenant_profiles.router)
app.include_router(notifications.router)


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected", "environment": settings.environment}
    except Exception:
        return {"status": "degraded", "database": "unavailable", "environment": settings.environment}


@app.get("/readiness")
def readiness():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected", "environment": settings.environment}
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"status": "not_ready", "database": "unavailable", "error": str(exc)}) from exc
