import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.assets import demo_user_id
from app.db.session import get_db
from app.schemas import MemoryRead, MemorySearchRequest, MemorySearchResult
from app.services import assets as asset_service
from app.services import memory as memory_service

router = APIRouter(prefix="/memory", tags=["memory"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/search", response_model=list[MemorySearchResult])
def search_memory(payload: MemorySearchRequest, db: DbSession) -> list[MemorySearchResult]:
    user_id = demo_user_id()
    if payload.asset_id and asset_service.get_asset(db, payload.asset_id, user_id) is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return [MemorySearchResult(memory=MemoryRead.model_validate(memory), similarity=similarity) for memory, similarity in memory_service.semantic_search(db, user_id, payload)]
