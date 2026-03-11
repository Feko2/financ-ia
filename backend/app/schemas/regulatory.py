from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ObligationResponse(BaseModel):
    id: int
    document_id: int
    document_title: str | None = None
    text: str
    obligation_type: str
    affected_entity_type: str
    deadline: str | None
    frequency: str | None
    severity: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ObligationListResponse(BaseModel):
    items: list[ObligationResponse]
    total: int
    page: int
    page_size: int


class RegulatoryChangeResponse(BaseModel):
    id: int
    document_id: int
    document_title: str | None = None
    previous_document_id: int | None
    change_summary: str
    new_obligations: Any | None
    removed_obligations: Any | None
    modified_obligations: Any | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DeadlineEntry(BaseModel):
    obligation_id: int
    document_id: int
    document_title: str
    obligation_text: str
    deadline: str
    affected_entity_type: str
    severity: str


class RegulatoryOverview(BaseModel):
    total_obligations: int
    active_obligations: int
    recent_changes: list[RegulatoryChangeResponse]
    upcoming_deadlines: list[DeadlineEntry]
    obligations_by_type: dict[str, int]
    obligations_by_entity: dict[str, int]
