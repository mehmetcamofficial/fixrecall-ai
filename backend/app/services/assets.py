import time
import uuid
from collections.abc import Callable
from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, selectinload

from app.models import Asset, Incident, RepairEvent, User
from app.schemas import AssetCreate, AssetUpdate, TimelineItem

T = TypeVar("T")


def _transaction(session: Session, operation: Callable[[], T], attempts: int = 3) -> T:
    """Retry CockroachDB serialization failures; keep operations idempotent."""
    for attempt in range(attempts):
        try:
            result = operation()
            session.commit()
            return result
        except OperationalError as exc:
            session.rollback()
            if getattr(exc.orig, "sqlstate", None) != "40001" or attempt == attempts - 1:
                raise
            time.sleep(0.05 * (2**attempt))
    raise RuntimeError("transaction retry exhausted")


def ensure_demo_user(session: Session, user_id: uuid.UUID) -> None:
    if session.get(User, user_id) is None:
        _transaction(session, lambda: session.add(User(id=user_id, email="demo@fixrecall.local", full_name="Demo User")))


def list_assets(session: Session, user_id: uuid.UUID) -> list[Asset]:
    return list(session.scalars(select(Asset).where(Asset.user_id == user_id).order_by(Asset.created_at.desc())))


def get_asset(session: Session, asset_id: uuid.UUID, user_id: uuid.UUID) -> Asset | None:
    return session.scalar(select(Asset).where(Asset.id == asset_id, Asset.user_id == user_id))


def create_asset(session: Session, payload: AssetCreate, user_id: uuid.UUID) -> Asset:
    ensure_demo_user(session, user_id)
    asset = Asset(user_id=user_id, **payload.model_dump())
    _transaction(session, lambda: session.add(asset))
    session.refresh(asset)
    return asset


def update_asset(session: Session, asset: Asset, payload: AssetUpdate) -> Asset:
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(asset, key, value)
    _transaction(session, lambda: session.add(asset))
    session.refresh(asset)
    return asset


def get_timeline(session: Session, asset_id: uuid.UUID) -> list[TimelineItem]:
    incidents = session.scalars(
        select(Incident).where(Incident.asset_id == asset_id).options(selectinload(Incident.repair_events))
    ).all()
    items: list[TimelineItem] = []
    for incident in incidents:
        items.append(TimelineItem(id=incident.id, kind="incident", title=incident.title, description=incident.description, occurred_at=incident.created_at))
        items.extend(TimelineItem(id=event.id, kind="repair", title=event.event_type, description=event.description, occurred_at=event.created_at) for event in incident.repair_events)
    return sorted(items, key=lambda item: item.occurred_at, reverse=True)
