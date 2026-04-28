from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .models import TransactionType


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    active: bool


class CrewCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class CrewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    active: bool


class ItemCreate(BaseModel):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=160)
    category_id: int
    unit: str = Field(min_length=1, max_length=32)
    low_stock_threshold: Decimal = Field(default=Decimal("0"), ge=0)
    initial_stock: Decimal = Field(default=Decimal("0"), ge=0)
    initial_stock_date: date | None = None


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    category_id: int
    category_name: str
    unit: str
    low_stock_threshold: Decimal
    active: bool
    warehouse_stock: Decimal
    low_stock: bool


class TransactionCreate(BaseModel):
    date: date
    item_id: int
    type: TransactionType
    quantity: Decimal = Field(gt=0)
    crew_id: int | None = None
    notes: str | None = None


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    item_id: int
    item_code: str
    item_name: str
    type: str
    quantity: Decimal
    crew_id: int | None
    crew_name: str | None
    notes: str | None
    created_at: datetime


class WarehouseStockRead(BaseModel):
    item_id: int
    item_code: str
    item_name: str
    category_name: str
    unit: str
    quantity: Decimal
    low_stock_threshold: Decimal
    low_stock: bool


class CrewStockRead(BaseModel):
    crew_id: int
    crew_name: str
    item_id: int
    item_code: str
    item_name: str
    unit: str
    quantity: Decimal


class DashboardRead(BaseModel):
    active_items: int
    low_stock_items: list[WarehouseStockRead]
    recent_transactions: list[TransactionRead]
