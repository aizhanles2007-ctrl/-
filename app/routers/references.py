"""Справочники (категории, поставщики) и складские транзакции."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database.db import get_session
from app.database.models import (
    Category, CategoryCreate, CategoryRead,
    Item, StockTransaction, TransactionCreate, TransactionRead,
    Supplier, SupplierCreate, SupplierRead,
)

router = APIRouter(tags=["references"])


@router.get("/categories", response_model=List[CategoryRead])
def list_categories(session: Session = Depends(get_session)):
    return session.exec(select(Category)).all()


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(data: CategoryCreate, session: Session = Depends(get_session)):
    obj = Category.model_validate(data)
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


@router.get("/suppliers", response_model=List[SupplierRead])
def list_suppliers(session: Session = Depends(get_session)):
    return session.exec(select(Supplier)).all()


@router.post("/suppliers", response_model=SupplierRead, status_code=status.HTTP_201_CREATED)
def create_supplier(data: SupplierCreate, session: Session = Depends(get_session)):
    obj = Supplier.model_validate(data)
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj


@router.get("/transactions", response_model=List[TransactionRead])
def list_transactions(session: Session = Depends(get_session)):
    return session.exec(select(StockTransaction)).all()


@router.post("/transactions", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(data: TransactionCreate, session: Session = Depends(get_session)):
    """Приход/расход товара: меняет остаток и пишет запись в лог."""
    item = session.get(Item, data.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Товар не найден")
    if item.quantity + data.change < 0:
        raise HTTPException(status_code=400, detail="Недостаточно товара на складе")
    item.quantity += data.change
    tx = StockTransaction.model_validate(data)
    session.add_all([item, tx])
    session.commit()
    session.refresh(tx)
    return tx
