# app/routers/analyze.py
import logging
from fastapi import APIRouter, HTTPException, status, Request, Response, File, UploadFile
from app.ai.llama_client import extract_deadlines_with_llama
from app.utils.text_utils import sanitize_text
from app.utils.date_utils import adjust_to_business_day
from app.utils.pdf_utils import extract_text_from_pdf
from datetime import datetime, date as Date 
from app.schemas import FormInput # 👈 Import date type with alias

router = APIRouter()
logger = logging.getLogger(__name__)

from app.schemas import AnalyzeInput, AnalysisResponse, DeadlineOutput, ExtractedDeadline, DeadlineAnalysisRequest

@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_deadlines(request: AnalyzeInput, req: Request, response: Response):
    correlation_id = req.state.correlation_id

    # Normalize to a common internal representation
    if request.source_type == "email":
        clean_text = sanitize_text(f"Betreff: {request.subject}\n\n{request.body}")
        source_channel = "email"
        case_id = request.case_id
        document_id = request.message_id
        contract_type = request.contract_type
    elif request.source_type == "court_portal":
        clean_text = sanitize_text(request.full_text)
        source_channel = "court_portal"
        case_id = request.case_id
        document_id = request.document_id or request.portal_id
        contract_type = request.contract_type
    elif request.source_type == "form":
        clean_text = sanitize_text(request.user_input)
        source_channel = f"form:{request.form_type}"
        case_id = request.case_id
        document_id = request.document_id
        contract_type = request.contract_type
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "UNSUPPORTED_SOURCE", "message": "Unknown source_type"}
        )

    if not clean_text.strip():
        logger.warning("Empty text after normalization", extra={"correlation_id": correlation_id})
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": "MISSING_TEXT",
                "message": "No extractable text found.",
                "correlation_id": correlation_id
            }
        )

    today = datetime.utcnow().date().isoformat()

    try:
        extracted_deadlines: list[ExtractedDeadline] = await extract_deadlines_with_llama(
            text=clean_text,
            contract_type=contract_type,
            current_date=today
        )
    except Exception as e:
        logger.error("LLaMA processing failed", extra={"correlation_id": correlation_id, "error": str(e)})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "PROCESSING_ERROR",
                "message": "Failed to process legal text.",
                "correlation_id": correlation_id
            }
        )

    # Build output
    output_deadlines = []
    for dl in extracted_deadlines:
        # ✅ FIX: Parse string date to date object
        try:
            deadline_date = Date.fromisoformat(dl.date)
        except ValueError:
            logger.warning(
                "Skipping deadline with invalid date format",
                extra={"correlation_id": correlation_id, "raw_date": dl.date}
            )
            continue  # or raise error if strict mode desired

        adjusted_date = adjust_to_business_day(deadline_date)  # now safe!
        source_span = (
            {"start": dl.source_span_start, "end": dl.source_span_end}
            if dl.source_span_start is not None and dl.source_span_end is not None
            else None
        )
        output_deadlines.append(
            DeadlineOutput(
                date=adjusted_date.isoformat(),
                title=dl.title,
                description=dl.description,
                confidence=min(max(dl.confidence, 0.0), 1.0),
                source_span=source_span,
                legal_basis=dl.legal_basis,
                source_channel=source_channel,
                case_id=case_id,
                document_id=document_id
            )
        )

    if not output_deadlines:
        logger.info("No deadlines detected", extra={"correlation_id": correlation_id})
        return Response(status_code=204)

    logger.info("Deadlines extracted successfully", extra={
        "correlation_id": correlation_id,
        "deadline_count": len(output_deadlines)
    })
    return AnalysisResponse(deadlines=output_deadlines)

# ...

@router.post("/analyze/pdf", response_model=AnalysisResponse)
async def analyze_pdf(
    file: UploadFile = File(...),
    source_channel: str = "upload",  # optional: you could remove this since it's overridden
    contract_type: str = "unknown",
    case_id: str | None = None,
    document_id: str | None = None,
    req: Request = None,
    response: Response = None
):
    correlation_id = req.state.correlation_id if req and hasattr(req.state, 'correlation_id') else "no-correlation"

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail={"error_code": "INVALID_FILE_TYPE", "message": "Only PDF files allowed."}
        )

    try:
        contents = await file.read()
        if len(contents) == 0:
            raise ValueError("Empty file")
        if len(contents) > 10 * 1024 * 1024:
            raise ValueError("File too large")
    except Exception as e:
        logger.warning("Invalid PDF upload", extra={"correlation_id": correlation_id, "error": str(e)})
        raise HTTPException(
            status_code=400,
            detail={"error_code": "INVALID_FILE", "message": "Invalid or empty PDF."}
        )

    try:
        raw_text = extract_text_from_pdf(contents)
        if not raw_text.strip():
            logger.info("PDF contains no extractable text", extra={"correlation_id": correlation_id})
            return Response(status_code=204)
    except Exception as e:
        logger.error("PDF text extraction failed", extra={"correlation_id": correlation_id, "error": str(e)})
        raise HTTPException(
            status_code=422,
            detail={"error_code": "PDF_EXTRACTION_FAILED", "message": "Could not extract text from PDF."}
        )

    # ✅ CORRECT: Instantiate FormInput, not AnalyzeInput
    pdf_input = FormInput(
        source_type="form",
        form_type="pdf_upload",
        user_input=raw_text,
        submitted_at=datetime.utcnow().isoformat(),
        case_id=case_id,
        document_id=document_id,
        contract_type=contract_type,
        locale="de-AT"
    )

    return await analyze_deadlines(pdf_input, req, response)