from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class OutlookSyncRequest(BaseModel):
    deadline_id: str
    advocate_email: str
    title: str
    due_datetime: datetime
    description: Optional[str] = None

class OutlookSyncResponse(BaseModel):
    success: bool
    event_id: Optional[str] = None
    message: str