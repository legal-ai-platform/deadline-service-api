# app/routers/deadlines.py
import logging
from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.model import Deadline
from app.db import get_session

logger = logging.getLogger(__name__)

router = APIRouter()

# --- Helper functions (unchanged) ---
def calculate_priority(final_end: date) -> str:
    days_left = (final_end - date.today()).days
    if days_left <= 3:
        return "critical"
    elif days_left <= 7:
        return "soon"
    else:
        return "ok"

def calculate_gap(auto_end: date, final_end: date) -> int:
    return (final_end - auto_end).days

# --- Request/Response Models ---
class DeadlineCreate(BaseModel):
    id: str
    title: str
    norm: str
    case_number: str
    client: str
    court: str
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    auto_end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    attorney_id: str

class DeadlineUpdate(BaseModel):
    final_end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    comment: str

class DeadlineResponse(BaseModel):
    id: str
    title: str
    norm: str
    case_number: str
    client: str
    court: str
    start_date: str
    auto_end_date: str
    final_end_date: str
    gap_days: int
    priority: str
    status: str
    attorney_id: str
    last_modified: str

class DeadlineListResponse(BaseModel):
    data: List[DeadlineResponse]

# --- Endpoints ---

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=DeadlineResponse)
def create_deadline(deadline_in: DeadlineCreate, session: Session = Depends(get_session)):
    # Check if ID already exists
    existing = session.get(Deadline, deadline_in.id)
    if existing:
        raise HTTPException(status_code=409, detail="Deadline ID already exists")

    # Create new deadline
    new_deadline = Deadline(
        id=deadline_in.id,
        title=deadline_in.title,
        norm=deadline_in.norm,
        case_number=deadline_in.case_number,
        client=deadline_in.client,
        court=deadline_in.court,
        start_date=date.fromisoformat(deadline_in.start_date),
        auto_end_date=date.fromisoformat(deadline_in.auto_end_date),
        final_end_date=date.fromisoformat(deadline_in.auto_end_date),  # same as auto initially
        status="ingested",
        attorney_id=deadline_in.attorney_id,
        comment="",
        last_modified=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    session.add(new_deadline)
    session.commit()
    session.refresh(new_deadline)

    return {
        "id": new_deadline.id,
        "title": new_deadline.title,
        "norm": new_deadline.norm,
        "case_number": new_deadline.case_number,
        "client": new_deadline.client,
        "court": new_deadline.court,
        "start_date": new_deadline.start_date.isoformat(),
        "auto_end_date": new_deadline.auto_end_date.isoformat(),
        "final_end_date": new_deadline.final_end_date.isoformat(),
        "gap_days": 0,
        "priority": calculate_priority(new_deadline.final_end_date),
        "status": new_deadline.status,
        "attorney_id": new_deadline.attorney_id,
        "last_modified": new_deadline.last_modified
    }

@router.get("/", response_model=DeadlineListResponse)
def list_deadlines(
    q: Optional[str] = None,
    due: Optional[str] = None,
    status_filter: Optional[str] = None,
    session: Session = Depends(get_session)
):
    query = select(Deadline)
    if status_filter in ("ingested", "validated", "confirmed"):
        query = query.where(Deadline.status == status_filter)
    
    deadlines = session.exec(query).all()

    # Apply search & due filters in Python (MVP simplicity)
    result = []
    for d in deadlines:
        include = True
        if q:
            q_lower = q.lower()
            if not (q_lower in d.case_number.lower() or
                    q_lower in d.client.lower() or
                    q_lower in d.title.lower() or
                    q_lower in d.court.lower()):
                include = False
        
        if include and due == "today":
            if d.final_end_date != date.today():
                include = False
        elif include and due == "3d":
            if d.final_end_date > date.today():
                include = False

        if include:
            result.append({
                "id": d.id,
                "title": d.title,
                "norm": d.norm,
                "case_number": d.case_number,
                "client": d.client,
                "court": d.court,
                "start_date": d.start_date.isoformat(),
                "auto_end_date": d.auto_end_date.isoformat(),
                "final_end_date": d.final_end_date.isoformat(),
                "gap_days": calculate_gap(d.auto_end_date, d.final_end_date),
                "priority": calculate_priority(d.final_end_date),
                "status": d.status,
                "attorney_id": d.attorney_id,
                "last_modified": d.last_modified
            })
    
    return {"data": result}

@router.get("/{deadline_id}", response_model=DeadlineResponse)
def get_deadline(deadline_id: str, session: Session = Depends(get_session)):
    dl = session.get(Deadline, deadline_id)
    if not dl:
        raise HTTPException(status_code=404, detail="Deadline not found")
    
    return {
        "id": dl.id,
        "title": dl.title,
        "norm": dl.norm,
        "case_number": dl.case_number,
        "client": dl.client,
        "court": dl.court,
        "start_date": dl.start_date.isoformat(),
        "auto_end_date": dl.auto_end_date.isoformat(),
        "final_end_date": dl.final_end_date.isoformat(),
        "gap_days": calculate_gap(dl.auto_end_date, dl.final_end_date),
        "priority": calculate_priority(dl.final_end_date),
        "status": dl.status,
        "attorney_id": dl.attorney_id,
        "last_modified": dl.last_modified
    }

@router.patch("/{deadline_id}", response_model=DeadlineResponse)
def update_deadline(
    deadline_id: str,
    update: DeadlineUpdate,
    session: Session = Depends(get_session)
):
    dl = session.get(Deadline, deadline_id)
    if not dl:
        raise HTTPException(status_code=404, detail="Deadline not found")

    final_date = date.fromisoformat(update.final_end_date)
    gap = calculate_gap(dl.auto_end_date, final_date)
    if gap != 0 and not update.comment.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="COMMENT_REQUIRED_WHEN_GAP"
        )

    dl.final_end_date = final_date
    dl.comment = update.comment
    dl.status = "confirmed"
    dl.last_modified = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    session.add(dl)
    session.commit()
    session.refresh(dl)

    return {
        "id": dl.id,
        "title": dl.title,
        "norm": dl.norm,
        "case_number": dl.case_number,
        "client": dl.client,
        "court": dl.court,
        "start_date": dl.start_date.isoformat(),
        "auto_end_date": dl.auto_end_date.isoformat(),
        "final_end_date": dl.final_end_date.isoformat(),
        "gap_days": calculate_gap(dl.auto_end_date, dl.final_end_date),
        "priority": calculate_priority(dl.final_end_date),
        "status": dl.status,
        "attorney_id": dl.attorney_id,
        "last_modified": dl.last_modified
    }