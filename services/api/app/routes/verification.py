from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.domain.models import (
    Claim, EvidenceItem, EvidenceStatus, ProfessionalProfile, Project,
    ReviewerGrant, VerificationDecision,
)
from app.routes.profiles import get_db, get_owner_id
from app.schemas.verification import (
    ReviewSubmissionRead, VerificationDecisionCreate, VerificationDecisionRead,
)

router = APIRouter(tags=["proof verification"])


def _active_reviewer(db: Session, owner_id: UUID) -> None:
    grant = db.query(ReviewerGrant).filter(
        ReviewerGrant.reviewer_owner_id == owner_id,
        ReviewerGrant.scope == "proof",
        ReviewerGrant.revoked_at.is_(None),
    ).first()
    if grant is None:
        raise HTTPException(status_code=403, detail="Active Proof reviewer authorization required")


def _claim(db: Session, claim_id: UUID) -> Claim:
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


def _evidence(db: Session, evidence_id: UUID) -> EvidenceItem:
    evidence = db.query(EvidenceItem).filter(EvidenceItem.id == evidence_id).first()
    if evidence is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return evidence


def _claimant_owner(db: Session, claim: Claim) -> UUID:
    profile = db.query(ProfessionalProfile).filter(ProfessionalProfile.id == claim.profile_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    return profile.owner_id


def _evidence_owner(db: Session, evidence: EvidenceItem) -> UUID:
    project = db.query(Project).filter(Project.id == evidence.project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    profile = db.query(ProfessionalProfile).filter(ProfessionalProfile.id == project.profile_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return profile.owner_id


@router.post("/profiles/me/claims/{claim_id}/submit-for-review", response_model=ReviewSubmissionRead)
def submit_claim_for_review(claim_id: UUID, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = db.query(ProfessionalProfile).filter(ProfessionalProfile.owner_id == owner_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    claim = db.query(Claim).filter(Claim.id == claim_id, Claim.profile_id == profile.id).first()
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.verification_status not in (EvidenceStatus.SELF_REPORTED, EvidenceStatus.REJECTED, EvidenceStatus.NEEDS_CHANGES):
        raise HTTPException(status_code=409, detail="Claim is already in review or verified")
    claim.verification_status = EvidenceStatus.PENDING_REVIEW
    record_audit_event(db, actor_owner_id=owner_id, event_type="claim.submitted_for_review", entity_type="claim", entity_id=claim.id)
    db.commit()
    return {"target_type": "claim", "target_id": claim.id, "status": claim.verification_status.value}


@router.post("/profiles/me/projects/{project_id}/evidence/{evidence_id}/submit-for-review", response_model=ReviewSubmissionRead)
def submit_evidence_for_review(project_id: UUID, evidence_id: UUID, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    profile = db.query(ProfessionalProfile).filter(ProfessionalProfile.owner_id == owner_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    project = db.query(Project).filter(Project.id == project_id, Project.profile_id == profile.id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    evidence = db.query(EvidenceItem).filter(EvidenceItem.id == evidence_id, EvidenceItem.project_id == project.id).first()
    if evidence is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    if evidence.verification_status not in (EvidenceStatus.SELF_REPORTED, EvidenceStatus.REJECTED, EvidenceStatus.NEEDS_CHANGES):
        raise HTTPException(status_code=409, detail="Evidence is already in review or verified")
    evidence.verification_status = EvidenceStatus.PENDING_REVIEW
    evidence.verifier_owner_id = None
    evidence.verified_at = None
    record_audit_event(db, actor_owner_id=owner_id, event_type="evidence.submitted_for_review", entity_type="evidence", entity_id=evidence.id)
    db.commit()
    return {"target_type": "evidence", "target_id": evidence.id, "status": evidence.verification_status.value}


def _apply_decision(db: Session, reviewer_id: UUID, target_type: str, target_id: UUID, payload: VerificationDecisionCreate):
    if target_type == "claim":
        target = _claim(db, target_id)
        claimant_id = _claimant_owner(db, target)
    else:
        target = _evidence(db, target_id)
        claimant_id = _evidence_owner(db, target)
    if claimant_id == reviewer_id:
        raise HTTPException(status_code=403, detail="Reviewers cannot verify their own claims or evidence")
    if payload.decision == "revoked":
        if target.verification_status != EvidenceStatus.VERIFIED:
            raise HTTPException(status_code=409, detail="Only a currently verified item can be revoked")
    elif target.verification_status != EvidenceStatus.PENDING_REVIEW:
        raise HTTPException(status_code=409, detail="Only items pending review can receive a decision")

    decision = VerificationDecision(
        reviewer_owner_id=reviewer_id,
        claim_id=target.id if target_type == "claim" else None,
        evidence_id=target.id if target_type == "evidence" else None,
        decision=payload.decision,
        rationale=payload.rationale,
    )
    db.add(decision)
    if payload.decision == "verified":
        target.verification_status = EvidenceStatus.VERIFIED
        if target_type == "evidence":
            target.verifier_owner_id = reviewer_id
            from sqlalchemy import func
            target.verified_at = func.now()
    elif payload.decision == "rejected":
        target.verification_status = EvidenceStatus.REJECTED
        if target_type == "evidence":
            target.verifier_owner_id = None
            target.verified_at = None
    elif payload.decision == "needs_changes":
        target.verification_status = EvidenceStatus.NEEDS_CHANGES
        if target_type == "evidence":
            target.verifier_owner_id = None
            target.verified_at = None
    else:
        target.verification_status = EvidenceStatus.PENDING_REVIEW
        if target_type == "evidence":
            target.verifier_owner_id = None
            target.verified_at = None

    record_audit_event(
        db, actor_owner_id=reviewer_id,
        event_type=f"{target_type}.verification_{payload.decision}",
        entity_type=target_type, entity_id=target.id,
        metadata={"decision_id": str(decision.id)},
    )
    db.commit()
    db.refresh(decision)
    return decision


@router.post("/review/claims/{claim_id}/decisions", response_model=VerificationDecisionRead, status_code=status.HTTP_201_CREATED)
def decide_claim(claim_id: UUID, payload: VerificationDecisionCreate, reviewer_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    _active_reviewer(db, reviewer_id)
    return _apply_decision(db, reviewer_id, "claim", claim_id, payload)


@router.post("/review/evidence/{evidence_id}/decisions", response_model=VerificationDecisionRead, status_code=status.HTTP_201_CREATED)
def decide_evidence(evidence_id: UUID, payload: VerificationDecisionCreate, reviewer_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    _active_reviewer(db, reviewer_id)
    return _apply_decision(db, reviewer_id, "evidence", evidence_id, payload)


@router.get("/profiles/me/verification-decisions", response_model=list[VerificationDecisionRead])
def list_my_verification_decisions(target_type: str, target_id: UUID, owner_id: UUID = Depends(get_owner_id), db: Session = Depends(get_db)):
    if target_type == "claim":
        target = db.query(Claim).filter(Claim.id == target_id).first()
        if target is None or _claimant_owner(db, target) != owner_id:
            raise HTTPException(status_code=404, detail="Verification history not found")
        query = db.query(VerificationDecision).filter(VerificationDecision.claim_id == target_id)
    elif target_type == "evidence":
        target = db.query(EvidenceItem).filter(EvidenceItem.id == target_id).first()
        if target is None or _evidence_owner(db, target) != owner_id:
            raise HTTPException(status_code=404, detail="Verification history not found")
        query = db.query(VerificationDecision).filter(VerificationDecision.evidence_id == target_id)
    else:
        raise HTTPException(status_code=422, detail="target_type must be claim or evidence")
    return query.order_by(VerificationDecision.decided_at.desc(), VerificationDecision.id.desc()).all()
