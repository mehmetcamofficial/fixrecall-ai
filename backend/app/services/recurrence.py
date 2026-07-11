import uuid
from collections import Counter
from datetime import timedelta

from app.models import Incident, Memory, RepairEvent
from app.schemas.guardian import RecurrenceAssessment


def detect_recurrence(incidents: list[Incident], repairs: list[RepairEvent], semantic: list[tuple[Memory, float]]) -> RecurrenceAssessment:
    matches: set[uuid.UUID] = set()
    reasons: list[str] = []
    groups = Counter((item.category or item.title).casefold() for item in incidents)
    repeated = {key for key, count in groups.items() if count > 1}
    for item in incidents:
        if (item.category or item.title).casefold() in repeated:
            matches.add(item.id)
    if matches:
        reasons.append("multiple incidents share a category or title")
    unsuccessful = [item for item in repairs if item.successful is False]
    if unsuccessful:
        matches.update(item.incident_id for item in unsuccessful)
        reasons.append("a previous repair was marked unsuccessful")
    parts = Counter(item.part_replaced.casefold() for item in repairs if item.part_replaced)
    repeated_parts = {part for part, count in parts.items() if count > 1}
    if repeated_parts:
        matches.update(item.incident_id for item in repairs if item.part_replaced and item.part_replaced.casefold() in repeated_parts)
        reasons.append("the same repair part was replaced more than once")
    unresolved = [item for item in incidents if not item.resolved]
    if len(unresolved) > 1:
        matches.update(item.id for item in unresolved)
        reasons.append("multiple related incidents remain unresolved")
    dated = sorted((item for item in incidents if item.created_at), key=lambda item: item.created_at)
    close_pairs = [(left, right) for left, right in zip(dated, dated[1:]) if right.created_at - left.created_at <= timedelta(days=90) and (left.category or left.title).casefold() == (right.category or right.title).casefold()]
    if close_pairs:
        matches.update(item.id for pair in close_pairs for item in pair)
        reasons.append("similar incidents occurred within 90 days")
    memory_ids = [memory.id for memory, similarity in semantic if similarity >= 0.65 and memory.memory_type in {"incident", "repair"}]
    if len(memory_ids) > 1:
        reasons.append("the question closely matches multiple prior incident or repair memories")
    detected = bool(matches or len(memory_ids) > 1)
    return RecurrenceAssessment(
        detected=detected, count=max(len(matches), len(memory_ids)) if detected else 0,
        related_incident_ids=sorted(matches, key=str), related_memory_ids=memory_ids,
        explanation="; ".join(reasons) if reasons else "No sufficient structured evidence of recurrence was found.",
    )
