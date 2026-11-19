"""CRUD-маршруты для товаров."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, col, select

from app.database.db import get_session
from app.database.models import Item, ItemCreate, ItemRead, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=List[ItemRead])
def list_items(
    search: Optional[str] = Query(None, description="Часть названия"),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    category_id: Optional[int] = None,
    offset: int = 0,
    limit: int = Query(100, le=500),
    session: Session = Depends(get_session),
):
    statement = select(Item)
    if search:
        # Параметризованный запрос — защита от SQL-инъекций
        statement = statement.where(col(Item.name).ilike(f"%{search}%"))
    if min_price is not None:
        statement = statement.where(Item.price >= min_price)
    if max_price is not None:
        statement = statement.where(Item.price <= max_price)
    if category_id is not None:
        statement = statement.where(Item.category_id == category_id)
    return session.exec(statement.offset(offset).limit(limit)).all()


@router.get("/{item_id}", response_model=ItemRead)
def get_item(item_id: int, session: Session = Depends(get_session)):
    item = session.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return item


@router.post("", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
def create_item(data: ItemCreate, session: Session = Depends(get_session)):
    item = Item.model_validate(data)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(item_id: int, data: ItemUpdate, session: Session = Depends(get_session)):
    item = session.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Товар не найден")
    item.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/{item_id}")
def delete_item(item_id: int, session: Session = Depends(get_session)):
    item = session.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Товар не найден")
    session.delete(item)
    session.commit()
    return {"message": f"Товар {item_id} удалён"}
