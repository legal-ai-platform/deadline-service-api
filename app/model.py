# app/models.py
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import date

class Deadline(SQLModel, table=True):
    id: str = Field(primary_key=True)
    title: str
    norm: str
    case_number: str
    client: str
    court: str
    start_date: date
    auto_end_date: date
    final_end_date: date
    status: str
    attorney_id: str
    comment: str = ""
    last_modified: str