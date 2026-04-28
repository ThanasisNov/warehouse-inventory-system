import os
from datetime import date
from decimal import Decimal
from io import BytesIO

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from .database import Base, engine, get_db
from .demo_data import seed_demo_data
from .models import Category, Crew, Item, Transaction, TransactionType
from .schemas import (
    CategoryCreate,
    CategoryRead,
    CrewCreate,
    CrewRead,
    DashboardRead,
    ItemCreate,
    ItemRead,
    TransactionCreate,
    TransactionRead,
)
from .stock import crew_stock_for_item, crew_stock_rows, warehouse_stock_for_item, warehouse_stock_rows

app = FastAPI(title="Warehouse Inventory API")


def cors_origins() -> list[str]:
    origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
    frontend_url = os.getenv("FRONTEND_URL")
    if frontend_url:
        origins.append(frontend_url.rstrip("/"))
    return origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    seed_demo_data()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def item_to_read(db: Session, item: Item) -> ItemRead:
    stock = warehouse_stock_for_item(db, item.id)
    return ItemRead(
        id=item.id,
        code=item.code,
        name=item.name,
        category_id=item.category_id,
        category_name=item.category.name,
        unit=item.unit,
        low_stock_threshold=item.low_stock_threshold,
        active=item.active,
        warehouse_stock=stock,
        low_stock=stock <= item.low_stock_threshold,
    )


def tx_to_read(tx: Transaction) -> TransactionRead:
    return TransactionRead(
        id=tx.id,
        date=tx.date,
        item_id=tx.item_id,
        item_code=tx.item.code,
        item_name=tx.item.name,
        type=tx.type,
        quantity=tx.quantity,
        crew_id=tx.crew_id,
        crew_name=tx.crew.name if tx.crew else None,
        notes=tx.notes,
        created_at=tx.created_at,
    )


def create_transaction_record(db: Session, payload: TransactionCreate) -> Transaction:
    item = db.get(Item, payload.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found.")
    if not item.active and payload.type != TransactionType.INITIAL_STOCK:
        raise HTTPException(status_code=400, detail="Cannot create transactions for inactive items.")

    crew_required = payload.type in {
        TransactionType.CHARGE,
        TransactionType.RETURN,
        TransactionType.CREW_DESTRUCTION,
    }
    if crew_required and not payload.crew_id:
        raise HTTPException(status_code=400, detail=f"{payload.type.value} requires a crew.")
    if not crew_required and payload.crew_id:
        raise HTTPException(status_code=400, detail=f"{payload.type.value} must not have a crew.")

    crew = db.get(Crew, payload.crew_id) if payload.crew_id else None
    if payload.crew_id and not crew:
        raise HTTPException(status_code=404, detail="Crew not found.")
    if crew and not crew.active:
        raise HTTPException(status_code=400, detail="Cannot create transactions for inactive crews.")

    if payload.type in {
        TransactionType.CHARGE,
        TransactionType.WAREHOUSE_DESTRUCTION,
        TransactionType.ADJUSTMENT_MINUS,
    }:
        available = warehouse_stock_for_item(db, payload.item_id)
        if available < payload.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Warehouse stock is not enough. Available: {available}.",
            )

    if payload.type in {TransactionType.RETURN, TransactionType.CREW_DESTRUCTION}:
        assert payload.crew_id is not None
        available = crew_stock_for_item(db, payload.crew_id, payload.item_id)
        if available < payload.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Crew stock is not enough. Available: {available}.",
            )

    tx = Transaction(
        date=payload.date,
        item_id=payload.item_id,
        type=payload.type.value,
        quantity=payload.quantity,
        crew_id=payload.crew_id,
        notes=payload.notes,
    )
    db.add(tx)
    db.flush()
    db.refresh(tx)
    return tx


@app.get("/api/categories", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)) -> list[Category]:
    return db.scalars(select(Category).order_by(Category.name)).all()


@app.post("/api/categories", response_model=CategoryRead)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> Category:
    category = Category(name=payload.name.strip())
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Category name already exists.")
    db.refresh(category)
    return category


@app.patch("/api/categories/{category_id}/inactive", response_model=CategoryRead)
def deactivate_category(category_id: int, db: Session = Depends(get_db)) -> Category:
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found.")
    category.active = False
    db.commit()
    db.refresh(category)
    return category


@app.get("/api/items", response_model=list[ItemRead])
def list_items(db: Session = Depends(get_db)) -> list[ItemRead]:
    items = db.scalars(select(Item).options(joinedload(Item.category)).order_by(Item.code)).all()
    return [item_to_read(db, item) for item in items]


@app.post("/api/items", response_model=ItemRead)
def create_item(payload: ItemCreate, db: Session = Depends(get_db)) -> ItemRead:
    category = db.get(Category, payload.category_id)
    if not category or not category.active:
        raise HTTPException(status_code=400, detail="Select an active category.")
    item = Item(
        code=payload.code.strip(),
        name=payload.name.strip(),
        category_id=payload.category_id,
        unit=payload.unit.strip(),
        low_stock_threshold=payload.low_stock_threshold,
    )
    db.add(item)
    try:
        db.flush()
        if payload.initial_stock > 0:
            create_transaction_record(
                db,
                TransactionCreate(
                    date=payload.initial_stock_date or date.today(),
                    item_id=item.id,
                    type=TransactionType.INITIAL_STOCK,
                    quantity=payload.initial_stock,
                    notes="Initial stock on item creation",
                ),
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Item code already exists.")
    db.refresh(item)
    return item_to_read(db, item)


@app.patch("/api/items/{item_id}/inactive", response_model=ItemRead)
def deactivate_item(item_id: int, db: Session = Depends(get_db)) -> ItemRead:
    item = db.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found.")
    item.active = False
    db.commit()
    db.refresh(item)
    return item_to_read(db, item)


@app.get("/api/crews", response_model=list[CrewRead])
def list_crews(db: Session = Depends(get_db)) -> list[Crew]:
    return db.scalars(select(Crew).order_by(Crew.name)).all()


@app.post("/api/crews", response_model=CrewRead)
def create_crew(payload: CrewCreate, db: Session = Depends(get_db)) -> Crew:
    crew = Crew(name=payload.name.strip())
    db.add(crew)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Crew name already exists.")
    db.refresh(crew)
    return crew


@app.patch("/api/crews/{crew_id}/inactive", response_model=CrewRead)
def deactivate_crew(crew_id: int, db: Session = Depends(get_db)) -> Crew:
    crew = db.get(Crew, crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found.")
    crew.active = False
    db.commit()
    db.refresh(crew)
    return crew


@app.get("/api/transactions", response_model=list[TransactionRead])
def list_transactions(
    item_id: int | None = None,
    crew_id: int | None = None,
    type: TransactionType | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
) -> list[TransactionRead]:
    query = select(Transaction).options(joinedload(Transaction.item), joinedload(Transaction.crew))
    if item_id:
        query = query.where(Transaction.item_id == item_id)
    if crew_id:
        query = query.where(Transaction.crew_id == crew_id)
    if type:
        query = query.where(Transaction.type == type.value)
    if date_from:
        query = query.where(Transaction.date >= date_from)
    if date_to:
        query = query.where(Transaction.date <= date_to)
    transactions = db.scalars(query.order_by(Transaction.date.desc(), Transaction.id.desc())).all()
    return [tx_to_read(tx) for tx in transactions]


@app.post("/api/transactions", response_model=TransactionRead)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)) -> TransactionRead:
    tx = create_transaction_record(db, payload)
    db.commit()
    db.refresh(tx)
    return tx_to_read(tx)


@app.get("/api/stock/warehouse")
def get_warehouse_stock(db: Session = Depends(get_db)) -> list[dict]:
    return warehouse_stock_rows(db)


@app.get("/api/stock/crews")
def get_crew_stock(crew_id: int | None = Query(default=None), db: Session = Depends(get_db)) -> list[dict]:
    return crew_stock_rows(db, crew_id)


@app.get("/api/dashboard", response_model=DashboardRead)
def dashboard(db: Session = Depends(get_db)) -> DashboardRead:
    low_stock = [row for row in warehouse_stock_rows(db) if row["low_stock"]]
    recent = db.scalars(
        select(Transaction)
        .options(joinedload(Transaction.item), joinedload(Transaction.crew))
        .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        .limit(8)
    ).all()
    return DashboardRead(
        active_items=db.scalar(select(func.count()).select_from(Item).where(Item.active.is_(True))) or 0,
        low_stock_items=low_stock,
        recent_transactions=[tx_to_read(tx) for tx in recent],
    )


def workbook_response(filename: str, rows: list[dict]) -> StreamingResponse:
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    if rows:
        headers = list(rows[0].keys())
        ws.append(headers)
        for row in rows:
            ws.append([str(row[column]) if isinstance(row[column], Decimal) else row[column] for column in headers])
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/reports/warehouse-stock.xlsx")
def export_warehouse_stock(db: Session = Depends(get_db)) -> StreamingResponse:
    return workbook_response("warehouse-stock.xlsx", warehouse_stock_rows(db))


@app.get("/api/reports/crew-stock.xlsx")
def export_crew_stock(db: Session = Depends(get_db)) -> StreamingResponse:
    return workbook_response("crew-stock.xlsx", crew_stock_rows(db))


@app.get("/api/reports/transactions.xlsx")
def export_transactions(db: Session = Depends(get_db)) -> StreamingResponse:
    rows = [tx_to_read(tx).model_dump() for tx in db.scalars(
        select(Transaction)
        .options(joinedload(Transaction.item), joinedload(Transaction.crew))
        .order_by(Transaction.date.desc(), Transaction.id.desc())
    ).all()]
    return workbook_response("transactions.xlsx", rows)
