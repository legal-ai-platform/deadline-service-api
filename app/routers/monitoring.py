# app/routers/monitoring.py
from fastapi import APIRouter
from core.metrics import get_metrics
from datetime import datetime

router = APIRouter()

@router.get("/metrics")
async def metrics():
    data = get_metrics()
    total = len(data)
    errors = len([m for m in data if m.status_code >= 400])
    avg_latency = sum(m.duration_ms for m in data) / total if total > 0 else 0
    
    return {
        "requests_total": total,
        "errors_total": errors,
        "avg_latency_ms": round(avg_latency, 2),
        "uptime_since": "process start"  # MVP: no real uptime tracking
    }