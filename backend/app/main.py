from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import interactions, hcps, chat

settings = get_settings()

# Create tables on startup (fine for an assignment/demo; use Alembic migrations in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First CRM - HCP Module API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hcps.router)
app.include_router(interactions.router)
app.include_router(chat.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "mock_mode": settings.mock_mode}
