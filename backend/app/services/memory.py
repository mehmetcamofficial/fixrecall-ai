import json
import math
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import Select, select, text
from sqlalchemy.orm import Session

from app.models import Memory
from app.schemas import MemoryCreate, MemorySearchRequest
from app.services.assets import _transaction
from app.services.embeddings import get_embedding_provider

TYPE_IMPORTANCE = {
    "repair": Decimal("0.8500"), "incident": Decimal("0.8000"),
    "warranty": Decimal("0.7500"), "document": Decimal("0.6500"),
    "ai_observation": Decimal("0.6000"), "asset": Decimal("0.5000"),
}
TYPE_CONFIDENCE = {
    "repair": Decimal("0.9000"), "document": Decimal("0.9000"),
    "warranty": Decimal("0.9000"), "incident": Decimal("0.8000"),
    "asset": Decimal("0.8000"), "ai_observation": Decimal("0.6000"),
}


def score_importance(payload: MemoryCreate) -> Decimal:
    base = TYPE_IMPORTANCE[payload.memory_type]
    if payload.metadata.get("severity") in {"high", "critical"}:
        base += Decimal("0.1000")
    if payload.metadata.get("resolved") is False:
        base += Decimal("0.0500")
    return min(base, Decimal("1.0000"))


def score_confidence(payload: MemoryCreate) -> Decimal:
    base = TYPE_CONFIDENCE[payload.memory_type]
    if payload.source_id is not None:
        base += Decimal("0.0500")
    return min(base, Decimal("1.0000"))


def _vector_literal(vector: list[float]) -> str:
    return "[" + ",".join(f"{value:.9g}" for value in vector) + "]"


def store_memory(session: Session, user_id: uuid.UUID, payload: MemoryCreate) -> Memory:
    vector = payload.embedding or get_embedding_provider().embed(f"{payload.title}\n{payload.content}")
    memory = Memory(
        user_id=user_id, asset_id=payload.asset_id, incident_id=payload.incident_id,
        memory_type=payload.memory_type, title=payload.title, content=payload.content,
        source_type=payload.source_type, source_id=payload.source_id,
        metadata_=payload.metadata, occurred_at=payload.occurred_at or datetime.now(UTC),
        importance_score=payload.importance_score if payload.importance_score is not None else score_importance(payload),
        confidence=payload.confidence if payload.confidence is not None else score_confidence(payload),
    )

    def operation() -> None:
        session.add(memory)
        session.flush()
        literal = _vector_literal(vector)
        if session.bind and session.bind.dialect.name == "sqlite":
            memory.embedding = literal
            session.flush()
        else:
            session.execute(text("UPDATE memories SET embedding=CAST(:embedding AS VECTOR(1536)) WHERE id=:id"), {"embedding": literal, "id": memory.id})

    _transaction(session, operation)
    session.refresh(memory)
    return memory


def retrieve_memories(session: Session, user_id: uuid.UUID, asset_id: uuid.UUID) -> list[Memory]:
    return list(session.scalars(select(Memory).where(Memory.user_id == user_id, Memory.asset_id == asset_id).order_by(Memory.occurred_at.desc(), Memory.created_at.desc())))


def reconstruct_timeline(session: Session, user_id: uuid.UUID, asset_id: uuid.UUID) -> list[Memory]:
    return list(session.scalars(select(Memory).where(Memory.user_id == user_id, Memory.asset_id == asset_id).order_by(Memory.occurred_at.asc(), Memory.created_at.asc())))


def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    ln = math.sqrt(sum(a * a for a in left)); rn = math.sqrt(sum(b * b for b in right))
    return dot / (ln * rn) if ln and rn else 0.0


def semantic_search(session: Session, user_id: uuid.UUID, request: MemorySearchRequest) -> list[tuple[Memory, float]]:
    vector = request.embedding or get_embedding_provider().embed(request.query)
    filters = [Memory.user_id == user_id]
    if request.asset_id is not None:
        filters.append(Memory.asset_id == request.asset_id)
    if request.memory_types:
        filters.append(Memory.memory_type.in_(request.memory_types))
    if session.bind and session.bind.dialect.name == "sqlite":
        memories = list(session.scalars(select(Memory).where(*filters)))
        scored = [(item, _cosine(vector, json.loads(item.embedding))) for item in memories if item.embedding]
        return sorted((item for item in scored if item[1] >= request.minimum_similarity), key=lambda item: item[1], reverse=True)[:request.limit]

    query: Select[tuple[Memory, float]] = select(
        Memory, (1 - Memory.embedding.op("<=>")(text("CAST(:query_vector AS VECTOR(1536))"))).label("similarity")
    ).where(*filters, Memory.embedding.is_not(None)).order_by(text("similarity DESC")).limit(request.limit)
    rows = session.execute(query, {"query_vector": _vector_literal(vector)}).all()
    return [(memory, float(similarity)) for memory, similarity in rows if float(similarity) >= request.minimum_similarity]
