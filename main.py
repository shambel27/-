"""
TIAM Backend — የአዲስ አበባ ትራንስፖርት መሰረተ ልማት መረጃ አስተዳደር ሲስተም (API)
===================================================================
Run locally:   uvicorn app.main:app --reload
Render.com start command:  uvicorn app.main:app --host 0.0.0.0 --port $PORT
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine, SessionLocal
from .config import settings
from . import models
from .auth import hash_password
from .routers import auth, terminals, shelters, issues, notifications, reports, audit

# --- ሠንጠረዦችን መፍጠር (ለመጀመሪያ ጊዜ፣ ወይም Alembic migrations ትጠቀማለህ) ---
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TIAM API — የትራንስፖርት መሰረተ ልማት መረጃ አስተዳደር",
    description="Addis Ababa Transport Bureau — Infrastructure Asset Management backend",
    version="1.0.0",
)

origins = ["*"] if settings.cors_origins == "*" else [o.strip() for o in settings.cors_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(terminals.router)
app.include_router(shelters.router)
app.include_router(issues.router)
app.include_router(notifications.router)
app.include_router(reports.router)
app.include_router(audit.router)


@app.on_event("startup")
def create_first_admin():
    """
    ሲስተሙ ለመጀመሪያ ጊዜ ሲነሳ፣ ምንም ተጠቃሚ ከሌለ አንድ የ admin አካውንት በራስ-ሰር ይፈጥራል።
    Username/Password ያዘጋጀኸው FIRST_ADMIN_* environment variables ነው።
    *** መለያውን ከፈጠርክ በኋላ ወዲያውኑ የይለፍ ቃሉን ቀይር። ***
    """
    db = SessionLocal()
    try:
        if db.query(models.User).count() == 0:
            admin = models.User(
                username=settings.first_admin_username,
                password_hash=hash_password(settings.first_admin_password),
                full_name=settings.first_admin_full_name,
                role=models.RoleEnum.admin,
                is_active=True,
            )
            db.add(admin)
            db.commit()
            print(f"[TIAM] የመጀመሪያ admin ተፈጥሯል → username='{admin.username}'. "
                  f"እባክህ ወዲያውኑ ይለፍ ቃሉን ቀይር!")
    finally:
        db.close()


@app.get("/")
def root():
    return {
        "status": "ok",
        "system": "TIAM — Transport Infrastructure Asset Management",
        "docs": "/docs",
    }


@app.get("/api/health")
def health():
    return {"status": "healthy"}
