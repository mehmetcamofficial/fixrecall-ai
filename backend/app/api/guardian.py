import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.assets import demo_user_id
from app.db.session import get_db
from app.schemas.guardian import GuardianAnalyzeRequest, GuardianAnalyzeResponse
from app.services import assets, guardian

router = APIRouter(prefix="/assets", tags=["guardian"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/{asset_id}/guardian/analyze", response_model=GuardianAnalyzeResponse)
def analyze_asset(asset_id: uuid.UUID, payload: GuardianAnalyzeRequest, db: DbSession) -> GuardianAnalyzeResponse:
    user_id = demo_user_id()
    asset = assets.get_asset(db, asset_id, user_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return guardian.analyze(db, user_id, asset, payload)
