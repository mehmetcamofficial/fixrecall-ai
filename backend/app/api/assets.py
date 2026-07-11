import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas import AssetCreate, AssetRead, AssetUpdate, MemoryCreate, MemoryRead
from app.services import assets as service
from app.services import memory as memory_service

router = APIRouter(prefix="/assets", tags=["assets"])
DbSession = Annotated[Session, Depends(get_db)]


def demo_user_id() -> uuid.UUID:
    return uuid.UUID(get_settings().demo_user_id)


@router.get("", response_model=list[AssetRead])
def list_assets(db: DbSession) -> list[AssetRead]:
    return [AssetRead.model_validate(item) for item in service.list_assets(db, demo_user_id())]


@router.post("", response_model=AssetRead, status_code=status.HTTP_201_CREATED)
def create_asset(payload: AssetCreate, db: DbSession) -> AssetRead:
    user_id = demo_user_id()
    asset = service.create_asset(db, payload, user_id)
    memory_service.store_memory(db, user_id, MemoryCreate(
        asset_id=asset.id, memory_type="asset", title="Asset added",
        content=f"{asset.brand} {asset.model} was added to FixRecall.",
        source_type="asset", source_id=asset.id,
    ))
    return AssetRead.model_validate(asset)


def require_asset(asset_id: uuid.UUID, db: Session):
    asset = service.get_asset(db, asset_id, demo_user_id())
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.get("/{asset_id}", response_model=AssetRead)
def get_asset(asset_id: uuid.UUID, db: DbSession) -> AssetRead:
    return AssetRead.model_validate(require_asset(asset_id, db))


@router.patch("/{asset_id}", response_model=AssetRead)
def update_asset(asset_id: uuid.UUID, payload: AssetUpdate, db: DbSession) -> AssetRead:
    user_id = demo_user_id()
    asset = service.update_asset(db, require_asset(asset_id, db), payload)
    changed = sorted(payload.model_dump(exclude_unset=True))
    memory_service.store_memory(db, user_id, MemoryCreate(
        asset_id=asset.id, memory_type="asset", title="Asset updated",
        content=f"Updated fields: {', '.join(changed)}.", source_type="asset", source_id=asset.id,
        metadata={"changed_fields": changed},
    ))
    return AssetRead.model_validate(asset)


@router.get("/{asset_id}/memory", response_model=list[MemoryRead])
def memories(asset_id: uuid.UUID, db: DbSession) -> list[MemoryRead]:
    require_asset(asset_id, db)
    return [MemoryRead.model_validate(item) for item in memory_service.retrieve_memories(db, demo_user_id(), asset_id)]


@router.get("/{asset_id}/timeline", response_model=list[MemoryRead])
def timeline(asset_id: uuid.UUID, db: DbSession) -> list[MemoryRead]:
    require_asset(asset_id, db)
    return [MemoryRead.model_validate(item) for item in memory_service.reconstruct_timeline(db, demo_user_id(), asset_id)]
