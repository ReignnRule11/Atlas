from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.domain.models import AuditEvent
from app.routes.profiles import get_db, get_owner_id
from app.schemas.audit import AuditEventRead

router = APIRouter(prefix="/profiles/me/audit-events", tags=["audit"])


@router.get("", response_model=list[AuditEventRead])
def list_my_audit_events(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
    owner_id: UUID = Depends(get_owner_id),
    db: Session = Depends(get_db),
):
    """Return only events attributed to the authenticated Atlas owner."""
    return (
        db.query(AuditEvent)
        .filter(AuditEvent.actor_owner_id == owner_id)
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
