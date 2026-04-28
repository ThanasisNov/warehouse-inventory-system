from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .models import Crew, Item, Transaction, TransactionType

WAREHOUSE_ADD_TYPES = {
    TransactionType.INITIAL_STOCK,
    TransactionType.PURCHASE,
    TransactionType.RETURN,
    TransactionType.ADJUSTMENT_PLUS,
}
WAREHOUSE_REMOVE_TYPES = {
    TransactionType.CHARGE,
    TransactionType.WAREHOUSE_DESTRUCTION,
    TransactionType.ADJUSTMENT_MINUS,
}
CREW_ADD_TYPES = {TransactionType.CHARGE}
CREW_REMOVE_TYPES = {TransactionType.RETURN, TransactionType.CREW_DESTRUCTION}


def _decimal(value: object) -> Decimal:
    return Decimal(value or 0).quantize(Decimal("0.001"))


def warehouse_stock_for_item(db: Session, item_id: int) -> Decimal:
    signed_quantity = case(
        (Transaction.type.in_([t.value for t in WAREHOUSE_ADD_TYPES]), Transaction.quantity),
        (Transaction.type.in_([t.value for t in WAREHOUSE_REMOVE_TYPES]), -Transaction.quantity),
        else_=0,
    )
    total = db.scalar(select(func.coalesce(func.sum(signed_quantity), 0)).where(Transaction.item_id == item_id))
    return _decimal(total)


def crew_stock_for_item(db: Session, crew_id: int, item_id: int) -> Decimal:
    signed_quantity = case(
        (Transaction.type.in_([t.value for t in CREW_ADD_TYPES]), Transaction.quantity),
        (Transaction.type.in_([t.value for t in CREW_REMOVE_TYPES]), -Transaction.quantity),
        else_=0,
    )
    total = db.scalar(
        select(func.coalesce(func.sum(signed_quantity), 0)).where(
            Transaction.crew_id == crew_id,
            Transaction.item_id == item_id,
        )
    )
    return _decimal(total)


def warehouse_stock_rows(db: Session) -> list[dict]:
    return [
        {
            "item_id": item.id,
            "item_code": item.code,
            "item_name": item.name,
            "category_name": item.category.name,
            "unit": item.unit,
            "quantity": warehouse_stock_for_item(db, item.id),
            "low_stock_threshold": item.low_stock_threshold,
            "low_stock": warehouse_stock_for_item(db, item.id) <= item.low_stock_threshold,
        }
        for item in db.scalars(select(Item).order_by(Item.code)).all()
    ]


def crew_stock_rows(db: Session, crew_id: int | None = None) -> list[dict]:
    crews = db.scalars(select(Crew).where(Crew.id == crew_id) if crew_id else select(Crew).order_by(Crew.name)).all()
    items = db.scalars(select(Item).order_by(Item.code)).all()
    rows: list[dict] = []
    for crew in crews:
        for item in items:
            quantity = crew_stock_for_item(db, crew.id, item.id)
            if quantity > 0:
                rows.append(
                    {
                        "crew_id": crew.id,
                        "crew_name": crew.name,
                        "item_id": item.id,
                        "item_code": item.code,
                        "item_name": item.name,
                        "unit": item.unit,
                        "quantity": quantity,
                    }
                )
    return rows
