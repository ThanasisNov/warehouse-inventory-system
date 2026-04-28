from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import Category, Crew, Item, Transaction, TransactionType
from .schemas import TransactionCreate


def get_or_create_category(db: Session, name: str) -> Category:
    category = db.scalar(select(Category).where(Category.name == name))
    if category:
        return category
    category = Category(name=name)
    db.add(category)
    db.flush()
    return category


def get_or_create_crew(db: Session, name: str) -> Crew:
    crew = db.scalar(select(Crew).where(Crew.name == name))
    if crew:
        return crew
    crew = Crew(name=name)
    db.add(crew)
    db.flush()
    return crew


def get_or_create_item(
    db: Session,
    code: str,
    name: str,
    category_id: int,
    unit: str,
    low_stock_threshold: Decimal,
) -> Item:
    item = db.scalar(select(Item).where(Item.code == code))
    if item:
        return item
    item = Item(
        code=code,
        name=name,
        category_id=category_id,
        unit=unit,
        low_stock_threshold=low_stock_threshold,
    )
    db.add(item)
    db.flush()
    return item


def add_seed_transaction_once(
    db: Session,
    item_id: int,
    tx_type: TransactionType,
    quantity: Decimal,
    crew_id: int | None,
    notes: str,
) -> None:
    exists = db.scalar(
        select(Transaction).where(
            Transaction.item_id == item_id,
            Transaction.type == tx_type.value,
            Transaction.quantity == quantity,
            Transaction.crew_id.is_(crew_id) if crew_id is None else Transaction.crew_id == crew_id,
            Transaction.notes == notes,
        )
    )
    if exists:
        return

    # Local import avoids a module import cycle at application startup.
    from .main import create_transaction_record

    create_transaction_record(
        db,
        TransactionCreate(
            date=date.today(),
            item_id=item_id,
            type=tx_type,
            quantity=quantity,
            crew_id=crew_id,
            notes=notes,
        ),
    )


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        electrical = get_or_create_category(db, "Electrical")
        plumbing = get_or_create_category(db, "Plumbing")
        safety = get_or_create_category(db, "Safety")

        cable = get_or_create_item(
            db,
            "EL-CABLE-2X1.5",
            "Cable 2x1.5",
            electrical.id,
            "m",
            Decimal("100"),
        )
        breaker = get_or_create_item(
            db,
            "EL-BREAKER-16A",
            "Breaker 16A",
            electrical.id,
            "pcs",
            Decimal("10"),
        )
        pipe = get_or_create_item(
            db,
            "PL-PIPE-20",
            "PVC Pipe 20mm",
            plumbing.id,
            "m",
            Decimal("50"),
        )
        gloves = get_or_create_item(
            db,
            "SF-GLOVES",
            "Work Gloves",
            safety.id,
            "pairs",
            Decimal("20"),
        )

        alpha = get_or_create_crew(db, "Crew Alpha")
        beta = get_or_create_crew(db, "Crew Beta")

        entries = [
            (cable.id, TransactionType.INITIAL_STOCK, Decimal("500"), None, "Seed initial stock"),
            (breaker.id, TransactionType.INITIAL_STOCK, Decimal("40"), None, "Seed initial stock"),
            (pipe.id, TransactionType.INITIAL_STOCK, Decimal("220"), None, "Seed initial stock"),
            (gloves.id, TransactionType.INITIAL_STOCK, Decimal("60"), None, "Seed initial stock"),
            (cable.id, TransactionType.CHARGE, Decimal("120"), alpha.id, "Project A"),
            (pipe.id, TransactionType.CHARGE, Decimal("30"), beta.id, "Repair job"),
            (gloves.id, TransactionType.CHARGE, Decimal("12"), alpha.id, "Safety issue"),
            (cable.id, TransactionType.RETURN, Decimal("20"), alpha.id, "Unused material"),
        ]
        for item_id, tx_type, quantity, crew_id, notes in entries:
            add_seed_transaction_once(db, item_id, tx_type, quantity, crew_id, notes)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
