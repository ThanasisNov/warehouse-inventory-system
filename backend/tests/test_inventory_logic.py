from datetime import date
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.main import create_transaction_record
from app.models import Category, Crew, Item, TransactionType
from app.schemas import TransactionCreate
from app.stock import crew_stock_for_item, warehouse_stock_for_item


@pytest.fixture()
def db() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def inventory(db: Session) -> dict[str, object]:
    category = Category(name="Materials")
    item = Item(
        code="MAT-001",
        name="Material",
        category=category,
        unit="m",
        low_stock_threshold=Decimal("0"),
    )
    crew = Crew(name="Crew A")
    db.add_all([category, item, crew])
    db.commit()
    return {"category": category, "item": item, "crew": crew}


def add_transaction(
    db: Session,
    item_id: int,
    tx_type: TransactionType,
    quantity: str,
    crew_id: int | None = None,
    tx_date: date = date(2026, 4, 28),
):
    transaction = create_transaction_record(
        db,
        TransactionCreate(
            date=tx_date,
            item_id=item_id,
            type=tx_type,
            quantity=Decimal(quantity),
            crew_id=crew_id,
        ),
    )
    db.commit()
    return transaction


def assert_validation_error(callable_, expected_detail: str) -> None:
    with pytest.raises(HTTPException) as exc_info:
        callable_()
    assert exc_info.value.status_code == 400
    assert expected_detail in exc_info.value.detail


def test_initial_stock_sets_correct_stock(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")

    assert warehouse_stock_for_item(db, item.id) == Decimal("25.000")


def test_purchase_increases_stock(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")
    add_transaction(db, item.id, TransactionType.PURCHASE, "15")

    assert warehouse_stock_for_item(db, item.id) == Decimal("40.000")


def test_charge_decreases_warehouse_and_increases_crew_stock(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")
    add_transaction(db, item.id, TransactionType.CHARGE, "7", crew_id=crew.id)

    assert warehouse_stock_for_item(db, item.id) == Decimal("18.000")
    assert crew_stock_for_item(db, crew.id, item.id) == Decimal("7.000")


def test_return_increases_warehouse_and_decreases_crew_stock(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")
    add_transaction(db, item.id, TransactionType.CHARGE, "7", crew_id=crew.id)
    add_transaction(db, item.id, TransactionType.RETURN, "3", crew_id=crew.id)

    assert warehouse_stock_for_item(db, item.id) == Decimal("21.000")
    assert crew_stock_for_item(db, crew.id, item.id) == Decimal("4.000")


def test_warehouse_destruction_decreases_stock(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")
    add_transaction(db, item.id, TransactionType.WAREHOUSE_DESTRUCTION, "6")

    assert warehouse_stock_for_item(db, item.id) == Decimal("19.000")


def test_crew_destruction_decreases_crew_stock(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")
    add_transaction(db, item.id, TransactionType.CHARGE, "7", crew_id=crew.id)
    add_transaction(db, item.id, TransactionType.CREW_DESTRUCTION, "2", crew_id=crew.id)

    assert warehouse_stock_for_item(db, item.id) == Decimal("18.000")
    assert crew_stock_for_item(db, crew.id, item.id) == Decimal("5.000")


def test_adjustment_plus_and_minus_work_correctly(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "25")
    add_transaction(db, item.id, TransactionType.ADJUSTMENT_PLUS, "4")
    add_transaction(db, item.id, TransactionType.ADJUSTMENT_MINUS, "9")

    assert warehouse_stock_for_item(db, item.id) == Decimal("20.000")


def test_prevent_charge_when_warehouse_stock_is_insufficient(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "5")

    assert_validation_error(
        lambda: add_transaction(db, item.id, TransactionType.CHARGE, "6", crew_id=crew.id),
        "Warehouse stock is not enough",
    )


def test_prevent_return_when_crew_stock_is_insufficient(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "5")
    add_transaction(db, item.id, TransactionType.CHARGE, "2", crew_id=crew.id)

    assert_validation_error(
        lambda: add_transaction(db, item.id, TransactionType.RETURN, "3", crew_id=crew.id),
        "Crew stock is not enough",
    )


def test_prevent_crew_destruction_when_crew_stock_is_insufficient(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "5")
    add_transaction(db, item.id, TransactionType.CHARGE, "2", crew_id=crew.id)

    assert_validation_error(
        lambda: add_transaction(db, item.id, TransactionType.CREW_DESTRUCTION, "3", crew_id=crew.id),
        "Crew stock is not enough",
    )


def test_prevent_warehouse_destruction_when_stock_is_insufficient(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "5")

    assert_validation_error(
        lambda: add_transaction(db, item.id, TransactionType.WAREHOUSE_DESTRUCTION, "6"),
        "Warehouse stock is not enough",
    )


def test_prevent_adjustment_minus_when_stock_is_insufficient(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "5")

    assert_validation_error(
        lambda: add_transaction(db, item.id, TransactionType.ADJUSTMENT_MINUS, "6"),
        "Warehouse stock is not enough",
    )


def test_decimal_quantities_are_supported(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "10.5")
    add_transaction(db, item.id, TransactionType.CHARGE, "2.25", crew_id=crew.id)
    add_transaction(db, item.id, TransactionType.RETURN, "0.75", crew_id=crew.id)

    assert warehouse_stock_for_item(db, item.id) == Decimal("9.000")
    assert crew_stock_for_item(db, crew.id, item.id) == Decimal("1.500")


def test_multiple_transactions_affecting_same_item(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "100")
    add_transaction(db, item.id, TransactionType.PURCHASE, "20")
    add_transaction(db, item.id, TransactionType.CHARGE, "15", crew_id=crew.id)
    add_transaction(db, item.id, TransactionType.RETURN, "5", crew_id=crew.id)
    add_transaction(db, item.id, TransactionType.WAREHOUSE_DESTRUCTION, "7")
    add_transaction(db, item.id, TransactionType.ADJUSTMENT_PLUS, "2")
    add_transaction(db, item.id, TransactionType.ADJUSTMENT_MINUS, "3")
    add_transaction(db, item.id, TransactionType.CREW_DESTRUCTION, "4", crew_id=crew.id)

    assert warehouse_stock_for_item(db, item.id) == Decimal("102.000")
    assert crew_stock_for_item(db, crew.id, item.id) == Decimal("6.000")


def test_backdated_transactions_do_not_break_calculations(db: Session, inventory: dict[str, object]) -> None:
    item = inventory["item"]
    crew = inventory["crew"]

    add_transaction(db, item.id, TransactionType.INITIAL_STOCK, "10", tx_date=date(2026, 4, 28))
    add_transaction(db, item.id, TransactionType.PURCHASE, "5", tx_date=date(2026, 1, 1))
    add_transaction(db, item.id, TransactionType.CHARGE, "3", crew_id=crew.id, tx_date=date(2025, 12, 31))

    assert warehouse_stock_for_item(db, item.id) == Decimal("12.000")
    assert crew_stock_for_item(db, crew.id, item.id) == Decimal("3.000")
