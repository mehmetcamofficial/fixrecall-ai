import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AssetBase(BaseModel):
    asset_type: str = Field(min_length=1, max_length=100)
    brand: str = Field(min_length=1, max_length=120)
    model: str = Field(min_length=1, max_length=160)
    serial_number: str | None = Field(default=None, max_length=200)
    purchase_date: date | None = None
    warranty_end_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    location_name: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_dates(self) -> "AssetBase":
        if self.purchase_date and self.warranty_end_date and self.warranty_end_date < self.purchase_date:
            raise ValueError("warranty_end_date cannot be before purchase_date")
        return self


class AssetCreate(AssetBase):
    pass


class AssetUpdate(BaseModel):
    asset_type: str | None = Field(default=None, min_length=1, max_length=100)
    brand: str | None = Field(default=None, min_length=1, max_length=120)
    model: str | None = Field(default=None, min_length=1, max_length=160)
    serial_number: str | None = Field(default=None, max_length=200)
    purchase_date: date | None = None
    warranty_end_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    location_name: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=5000)


class AssetRead(AssetBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TimelineItem(BaseModel):
    id: uuid.UUID
    kind: str
    title: str
    description: str | None
    occurred_at: datetime
