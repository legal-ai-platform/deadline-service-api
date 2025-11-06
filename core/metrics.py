# app/core/metrics.py
from dataclasses import dataclass
from time import time
from typing import List

@dataclass
class RequestMetric:
    timestamp: float
    status_code: int
    duration_ms: float

# In-memory store (MVP — resets on restart)
_metrics_store: List[RequestMetric] = []
MAX_STORE_SIZE = 1000  # prevent unbounded growth

def record_request(status_code: int, duration_ms: float):
    if len(_metrics_store) >= MAX_STORE_SIZE:
        _metrics_store.pop(0)  # remove oldest
    _metrics_store.append(RequestMetric(time(), status_code, duration_ms))

def get_metrics():
    return _metrics_store.copy()