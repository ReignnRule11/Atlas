from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.domain.models import (
    Claim, ClaimEvidenceLink, ClaimProjectLink, ClaimSkillLink,
    EvidenceItem, ProfessionalProfile, Project, Skill, Visibility,
)
from app.routes.profiles import get_db, get_owner_id
from app.schemas.claims import ClaimCreate, ClaimLinkCreate, ClaimLinkRead, ClaimRead, ClaimUpdate

router = APIRouter(prefix="/profiles/me/claims", tags=["proof graph"])

LINK_MODELS = {
    "evidence": (ClaimEvidenceLink, "evidence_id"),
    "skill": (ClaimSkillLink, "skill_id"),
    "project": (ClaimProjectLink, "project_id"),
}


def _profile(db: Session, owner_id: UUID) -> ProfessionalProfile:
    profile = db.query(ProfessionalProfile).filter(ProfessionalProfile.owner_id == owner_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


def _claim(db: Session, profile_id: UUID, claim_id: UUID) -> Claim:
    claim = db.query(Claim).filter(Claim.id == claim_id, Claim.profile_id == profile_id).first()
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


def _target_is_owned(db: Session, profile_id: UUID, target_type: str, target_id: UUID) -> bool:
    if target_type == "skill":
        return db.query(Skill.id).filter(Skill.id == target_id, Skill.profile_id == profile_id).first() is not None
    if target_type == "project":
        return db.query(Project.id).filter(Project.id == target_id, Project.profile_id == profile_id).first() is not None
    return (
        db.query(EvidenceItem.id)
        .join(Project, EvidenceItem.project_id == Project.id)
        .filter(EvidenceItem.id == target_id, Project.profile_id == profile_id)
        .first() is not None
    )


@router.get("", response_model=list[ClaimRead])
def list_claims(owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    return db.query(Claim).filter(Claim.profile_id == profile.id).order_by(Claim.created_at.desc()).all()


@router.post("", response_model=ClaimRead, status_code=status.HTTP_201_CREATED)
def create_claim(payload: ClaimCreate, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    claim = Claim(
        profile_id=profile.id,
        statement=payload.statement,
        description=payload.description,
        source="self_reported",
        verification_status="self_reported",
        visibility=Visibility.PRIVATE,
    )
    db.add(claim)
    db.flush()
    record_audit_event(db, actor_owner_id=owner_id, event_type="claim.created", entity_type="claim", entity_id=claim.id)
    db.commit()
    db.refresh(claim)
    return claim


@router.patch("/{claim_id}", response_model=ClaimRead)
def update_claim(claim_id: UUID, payload: ClaimUpdate, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    claim = _claim(db, profile.id, claim_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(claim, field, value)
    record_audit_event(
        db, actor_owner_id=owner_id, event_type="claim.updated",
        entity_type="claim", entity_id=claim.id,
        metadata={"changed_fields": sorted(updates.keys())},
    )
    db.commit()
    db.refresh(claim)
    return claim


@router.delete("/{claim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_claim(claim_id: UUID, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    claim = _claim(db, profile.id, claim_id)
    record_audit_event(db, actor_owner_id=owner_id, event_type="claim.deleted", entity_type="claim", entity_id=claim.id)
    db.delete(claim)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This claim has verification history and cannot be deleted") from exc


@router.get("/{claim_id}/links", response_model=list[ClaimLinkRead])
def list_claim_links(claim_id: UUID, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    _claim(db, profile.id, claim_id)
    results = []
    for target_type, (model, target_column) in LINK_MODELS.items():
        rows = db.query(model).filter(model.claim_id == claim_id).all()
        results.extend({"target_type": target_type, "target_id": getattr(row, target_column), "relationship_type": row.relationship_type} for row in rows)
    return results


@router.post("/{claim_id}/links", response_model=ClaimLinkRead, status_code=status.HTTP_201_CREATED)
def add_claim_link(claim_id: UUID, payload: ClaimLinkCreate, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    _claim(db, profile.id, claim_id)
    if not _target_is_owned(db, profile.id, payload.target_type, payload.target_id):
        raise HTTPException(status_code=404, detail="Target not found")
    allowed = {
        "evidence": {"supports", "demonstrates"},
        "skill": {"supports", "demonstrates"},
        "project": {"associated_with", "contributes_to"},
    }
    if payload.relationship_type not in allowed[payload.target_type]:
        raise HTTPException(status_code=422, detail="Relationship type is not valid for this target")
    model, target_column = LINK_MODELS[payload.target_type]
    link = model(claim_id=claim_id, **{target_column: payload.target_id}, relationship_type=payload.relationship_type)
    db.add(link)
    db.flush()
    record_audit_event(
        db, actor_owner_id=owner_id, event_type="claim.link_created",
        entity_type="claim", entity_id=claim_id,
        metadata={"target_type": payload.target_type, "target_id": str(payload.target_id), "relationship_type": payload.relationship_type},
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This claim relationship already exists") from exc
    return {"target_type": payload.target_type, "target_id": payload.target_id, "relationship_type": payload.relationship_type}


@router.delete("/{claim_id}/links/{target_type}/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_claim_link(claim_id: UUID, target_type: str, target_id: UUID, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = _profile(db, owner_id)
    _claim(db, profile.id, claim_id)
    if target_type not in LINK_MODELS:
        raise HTTPException(status_code=404, detail="Relationship not found")
    model, target_column = LINK_MODELS[target_type]
    link = db.query(model).filter(model.claim_id == claim_id, getattr(model, target_column) == target_id).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Relationship not found")
    record_audit_event(
        db, actor_owner_id=owner_id, event_type="claim.link_deleted",
        entity_type="claim", entity_id=claim_id,
        metadata={"target_type": target_type, "target_id": str(target_id), "relationship_type": link.relationship_type},
    )
    db.delete(link)
    db.commit()
