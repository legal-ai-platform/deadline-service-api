# app/routers/email.py
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel
from typing import Optional, List
from app.schemas import DeadlineAnalysisRequest, AnalysisResponse
from app.routers.analyze import analyze_deadlines  # reuse core logic

router = APIRouter()

class EmailAnalysisRequest(BaseModel):
    subject: str = ""
    body: str = ""
    received_at: str
    message_id: str
    sender: str
    attachments: List[str] = []
    case_id: Optional[str] = None
    source_channel: str = "email"

@router.post("/ingest/email", response_model=AnalysisResponse)
async def ingest_email(request: EmailAnalysisRequest, req: Request, response: Response):
    full_text = f"Betreff: {request.subject}\n\n{request.body}".strip()
    if not full_text:
        raise HTTPException(status_code=400, detail="Email has no subject or body.")

    analysis_request = DeadlineAnalysisRequest(
        text=full_text,
        source_channel=request.source_channel,
        contract_type="email",
        case_id=request.case_id,
        document_id=request.message_id,  # traceable to Outlook
        locale="de-AT"
    )

    return await analyze_deadlines(analysis_request, req, response)