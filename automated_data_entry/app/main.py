from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.routes import receipts, frontend_api

BASE_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="Automated Data Entry API",
    description="AI-powered Invoice Data Extraction",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Frontend contract endpoints: POST /extract, POST /export
app.include_router(
    frontend_api.router,
    tags=["Frontend API"],
)

# Legacy single-step upload endpoint: POST /api/receipts/upload
app.include_router(
    receipts.router,
    prefix="/api/receipts",
    tags=["Receipts"],
)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
    }


# Serve the unified frontend at "/" (mounted last so API routes take priority)
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    @app.get("/")
    async def root():
        return {
            "message": "Automated Data Entry API is running",
        }
