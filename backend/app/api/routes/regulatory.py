from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import DbSession
from app.models.document import Document, DocumentModule
from app.models.obligation import Obligation, ObligationStatus, ObligationType
from app.models.regulatory_change import RegulatoryChange
from app.schemas.regulatory import (
    DeadlineEntry,
    ObligationListResponse,
    ObligationResponse,
    RegulatoryChangeResponse,
    RegulatoryOverview,
)

router = APIRouter()


@router.get("/overview", response_model=RegulatoryOverview)
async def regulatory_overview(db: DbSession):
    total = (await db.execute(select(func.count(Obligation.id)))).scalar_one()
    active = (
        await db.execute(
            select(func.count(Obligation.id)).where(Obligation.status == ObligationStatus.ACTIVE)
        )
    ).scalar_one()

    # Recent changes
    changes_q = (
        select(RegulatoryChange, Document.title)
        .join(Document, RegulatoryChange.document_id == Document.id)
        .order_by(RegulatoryChange.created_at.desc())
        .limit(10)
    )
    changes_result = (await db.execute(changes_q)).all()
    recent_changes = [
        RegulatoryChangeResponse(
            id=r.RegulatoryChange.id,
            document_id=r.RegulatoryChange.document_id,
            document_title=r.title,
            previous_document_id=r.RegulatoryChange.previous_document_id,
            change_summary=r.RegulatoryChange.change_summary,
            new_obligations=r.RegulatoryChange.new_obligations,
            removed_obligations=r.RegulatoryChange.removed_obligations,
            modified_obligations=r.RegulatoryChange.modified_obligations,
            created_at=r.RegulatoryChange.created_at,
        )
        for r in changes_result
    ]

    # Upcoming deadlines
    deadlines_q = (
        select(Obligation, Document.title)
        .join(Document, Obligation.document_id == Document.id)
        .where(Obligation.deadline.isnot(None))
        .where(Obligation.status == ObligationStatus.ACTIVE)
        .order_by(Obligation.created_at.desc())
        .limit(10)
    )
    deadlines_result = (await db.execute(deadlines_q)).all()
    upcoming_deadlines = [
        DeadlineEntry(
            obligation_id=r.Obligation.id,
            document_id=r.Obligation.document_id,
            document_title=r.title,
            obligation_text=r.Obligation.text[:200],
            deadline=r.Obligation.deadline,
            affected_entity_type=r.Obligation.affected_entity_type,
            severity=r.Obligation.severity,
        )
        for r in deadlines_result
    ]

    # Breakdown by type
    type_q = (
        select(Obligation.obligation_type, func.count(Obligation.id))
        .group_by(Obligation.obligation_type)
    )
    type_result = (await db.execute(type_q)).all()
    by_type = {r[0].value: r[1] for r in type_result}

    # Breakdown by affected entity
    entity_q = (
        select(Obligation.affected_entity_type, func.count(Obligation.id))
        .group_by(Obligation.affected_entity_type)
    )
    entity_result = (await db.execute(entity_q)).all()
    by_entity = {r[0]: r[1] for r in entity_result}

    return RegulatoryOverview(
        total_obligations=total,
        active_obligations=active,
        recent_changes=recent_changes,
        upcoming_deadlines=upcoming_deadlines,
        obligations_by_type=by_type,
        obligations_by_entity=by_entity,
    )


@router.get("/obligations", response_model=ObligationListResponse)
async def list_obligations(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    obligation_type: str | None = None,
    affected_entity: str | None = None,
    severity: str | None = None,
    status: str | None = None,
):
    query = (
        select(Obligation, Document.title)
        .join(Document, Obligation.document_id == Document.id)
        .order_by(Obligation.created_at.desc())
    )

    if obligation_type:
        query = query.where(Obligation.obligation_type == obligation_type)
    if affected_entity:
        query = query.where(Obligation.affected_entity_type.ilike(f"%{affected_entity}%"))
    if severity:
        query = query.where(Obligation.severity == severity)
    if status:
        query = query.where(Obligation.status == status)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar_one()

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = (await db.execute(query)).all()

    items = [
        ObligationResponse(
            id=r.Obligation.id,
            document_id=r.Obligation.document_id,
            document_title=r.title,
            text=r.Obligation.text,
            obligation_type=r.Obligation.obligation_type.value,
            affected_entity_type=r.Obligation.affected_entity_type,
            deadline=r.Obligation.deadline,
            frequency=r.Obligation.frequency,
            severity=r.Obligation.severity,
            status=r.Obligation.status.value,
            created_at=r.Obligation.created_at,
        )
        for r in result
    ]

    return ObligationListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/changes", response_model=list[RegulatoryChangeResponse])
async def list_changes(
    db: DbSession,
    limit: int = Query(20, ge=1, le=100),
):
    query = (
        select(RegulatoryChange, Document.title)
        .join(Document, RegulatoryChange.document_id == Document.id)
        .order_by(RegulatoryChange.created_at.desc())
        .limit(limit)
    )
    result = (await db.execute(query)).all()
    return [
        RegulatoryChangeResponse(
            id=r.RegulatoryChange.id,
            document_id=r.RegulatoryChange.document_id,
            document_title=r.title,
            previous_document_id=r.RegulatoryChange.previous_document_id,
            change_summary=r.RegulatoryChange.change_summary,
            new_obligations=r.RegulatoryChange.new_obligations,
            removed_obligations=r.RegulatoryChange.removed_obligations,
            modified_obligations=r.RegulatoryChange.modified_obligations,
            created_at=r.RegulatoryChange.created_at,
        )
        for r in result
    ]


@router.get("/deadlines", response_model=list[DeadlineEntry])
async def list_deadlines(
    db: DbSession,
    affected_entity: str | None = None,
    limit: int = Query(20, ge=1, le=100),
):
    query = (
        select(Obligation, Document.title)
        .join(Document, Obligation.document_id == Document.id)
        .where(Obligation.deadline.isnot(None))
        .where(Obligation.status == ObligationStatus.ACTIVE)
        .order_by(Obligation.created_at.desc())
        .limit(limit)
    )
    if affected_entity:
        query = query.where(Obligation.affected_entity_type.ilike(f"%{affected_entity}%"))

    result = (await db.execute(query)).all()
    return [
        DeadlineEntry(
            obligation_id=r.Obligation.id,
            document_id=r.Obligation.document_id,
            document_title=r.title,
            obligation_text=r.Obligation.text[:200],
            deadline=r.Obligation.deadline,
            affected_entity_type=r.Obligation.affected_entity_type,
            severity=r.Obligation.severity,
        )
        for r in result
    ]
