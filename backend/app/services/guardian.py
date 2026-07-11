import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AgentAction, Asset, Document, Incident, RepairEvent
from app.schemas import MemoryCreate, MemorySearchRequest
from app.schemas.guardian import GuardianAnalyzeRequest, GuardianAnalyzeResponse, GuardianEvidence, WarrantyAssessment
from app.services.assets import _transaction
from app.services.memory import reconstruct_timeline, semantic_search, store_memory
from app.services.reasoning import get_reasoning_provider
from app.services.recurrence import detect_recurrence

DANGER_TERMS = {"spark", "sparks", "burning smell", "smoke", "gas leak", "refrigerant leak", "exposed wiring", "battery swelling", "high voltage", "high-voltage", "overheating", "water near", "electric shock"}


def _warranty(asset: Asset) -> WarrantyAssessment:
    if not asset.warranty_end_date:
        return WarrantyAssessment(status="unknown", evidence=["No warranty end date is recorded."])
    status = "active" if asset.warranty_end_date >= date.today() else "expired"
    return WarrantyAssessment(status=status, end_date=asset.warranty_end_date, evidence=[f"Recorded warranty end date: {asset.warranty_end_date.isoformat()}."])


def _audit(session: Session, *, success: bool, provider: str, asset_id: uuid.UUID, question_length: int, summary: str = "", dangerous: bool = False) -> None:
    action = AgentAction(action_name="guardian.analyze", input_data={"asset_id": str(asset_id), "question_length": question_length, "dangerous_condition_detected": dangerous}, output_data={"success": success, "summary": summary[:500], "provider": provider}, approval_status="required", executed_by=provider)
    _transaction(session, lambda: session.add(action))


def analyze(session: Session, user_id: uuid.UUID, asset: Asset, request: GuardianAnalyzeRequest) -> GuardianAnalyzeResponse:
    provider = get_reasoning_provider()
    dangerous = any(term in request.question.casefold() for term in DANGER_TERMS)
    try:
        timeline = reconstruct_timeline(session, user_id, asset.id)
        incidents = list(session.scalars(select(Incident).where(Incident.asset_id == asset.id).order_by(Incident.created_at.desc()).limit(20)))
        repairs = list(session.scalars(select(RepairEvent).join(Incident).where(Incident.asset_id == asset.id).order_by(RepairEvent.created_at.desc()).limit(30)))
        documents = list(session.scalars(select(Document).where(Document.user_id == user_id, Document.asset_id == asset.id).order_by(Document.created_at.desc()).limit(10)))
        semantic = semantic_search(session, user_id, MemorySearchRequest(query=request.question, asset_id=asset.id, limit=request.max_memories, minimum_similarity=-1))
        recurrence = detect_recurrence(incidents, repairs, semantic)
        evidence_rows = [GuardianEvidence(memory_id=m.id, memory_type=m.memory_type, title=m.title, occurred_at=m.occurred_at, similarity=similarity, source_type=m.source_type) for m, similarity in semantic]
        evidence = {
            "asset": {"type": asset.asset_type, "brand": asset.brand, "model": asset.model, "warranty_end_date": asset.warranty_end_date},
            "incidents": [{"title": i.title, "category": i.category, "severity": i.severity, "resolved": i.resolved} for i in incidents],
            "repairs": [{"event_type": r.event_type, "part_replaced": r.part_replaced, "successful": r.successful} for r in repairs],
            "documents": [{"document_type": d.document_type, "file_name": d.file_name, "extraction_status": d.extraction_status} for d in documents],
            "memories": [item.model_dump(mode="json") for item in evidence_rows],
            "recurrence": recurrence.model_dump(mode="json"),
        }
        result = provider.reason(request.question, evidence)
        if dangerous:
            result.requires_professional_service = True
            result.safety_warning = "Stop using the device. Disconnect power only when safe, do not open it, and contact a qualified professional."
            result.safe_checks = ["Move away from the device and keep others clear.", "Disconnect power only if this can be done safely without approaching the hazard."]
            result.recommended_next_action = "Contact a qualified professional before using the device again."
        observation_id = None
        if request.save_observation:
            observation = store_memory(session, user_id, MemoryCreate(asset_id=asset.id, memory_type="ai_observation", title="Guardian analysis", content=f"{result.summary}\nRecommended next action: {result.recommended_next_action}", source_type="guardian_agent", metadata={"provider": provider.name, "referenced_memory_ids": [str(item.memory_id) for item in evidence_rows]}, importance_score=Decimal("0.6000"), confidence=Decimal(str(result.confidence))))
            observation_id = observation.id
        _audit(session, success=True, provider=provider.name, asset_id=asset.id, question_length=len(request.question), summary=result.summary, dangerous=dangerous)
        return GuardianAnalyzeResponse(asset_id=asset.id, question=request.question, warranty=_warranty(asset), recurrence=recurrence, evidence=evidence_rows, provider=provider.name, development_fallback=provider.development_fallback, observation_memory_id=observation_id, **result.model_dump())
    except Exception:
        _audit(session, success=False, provider=provider.name, asset_id=asset.id, question_length=len(request.question), dangerous=dangerous)
        raise
