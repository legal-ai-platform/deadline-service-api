# app/main.py
import logging
import uuid
from pathlib import Path
from time import time
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import init_db
from app.routers import analyze, monitoring, deadlines, email, outlook_sync
from core.logging import setup_logging
from core.metrics import record_request


# Initialize structured logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Deadline Service API", version="0.1.0")

# Initialize database
init_db()

# Serve static files (dashboard, CSS, JS)
static_dir = Path(__file__).parent.parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    """Serve the main dashboard HTML at the root path."""
    html_path = static_dir / "dashboard.html"
    if not html_path.exists():
        return HTMLResponse(
            content="<h2>Dashboard not found. Please ensure `static/dashboard.html` exists.</h2>",
            status_code=404,
        )
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    request.state.correlation_id = correlation_id

    logger.info("Request received", extra={
        "correlation_id": correlation_id,
        "method": request.method,
        "url": str(request.url)
    })

    start_time = time()
    try:
        response: Response = await call_next(request)
        duration_ms = (time() - start_time) * 1000
        record_request(response.status_code, duration_ms)

        logger.info("Request completed", extra={
            "correlation_id": correlation_id,
            "status_code": response.status_code
        })
        response.headers["X-Correlation-ID"] = correlation_id
        return response

    except Exception as e:
        logger.error("Unhandled exception", extra={
            "correlation_id": correlation_id,
            "error": str(e)
        })
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.",
                "correlation_id": correlation_id
            }
        )


# Register all routers
app.include_router(analyze.router)
app.include_router(monitoring.router)
app.include_router(deadlines.router, prefix="/api/v1/deadlines")
app.include_router(email.router, prefix="/api/v1")
app.include_router(outlook_sync.router, prefix="/api/v1")


@app.get("/health")
async def health():
    """Health check endpoint."""
    missing = []
    if not settings.groq_api_key:
        missing.append("GROQ_API_KEY")
    if not settings.database_url:
        missing.append("DATABASE_URL")
    if missing:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "missing_env_vars": missing}
        )
    return {"status": "healthy", "version": "0.1.0"}