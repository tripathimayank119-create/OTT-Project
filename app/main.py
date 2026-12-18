from pathlib import Path

from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.tasks.sync_tasks import sync_ott_data
from app.api.v1.routers import include_routers

# Initialize FastAPI app
app = FastAPI(
    title="OTT Content Aggregator API",
    description="High-performance asynchronous OTT Content Aggregator API built with FastAPI, PostgreSQL, Redis and SQLAlchemy.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all API routers
include_routers(app)


@app.get("/")
async def health_check() -> dict:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "ott-content-aggregator-api",
        "version": "1.0.0",
    }


@app.post("/sync/start")
async def start_sync(background_tasks: BackgroundTasks) -> dict:
    """Start background data synchronization."""
    background_tasks.add_task(sync_ott_data)
    return {"message": "Sync task started in background"}


# Serve the frontend SPA. Registered last so /api/* routes take precedence.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")