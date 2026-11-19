"""Наполнение БД тестовыми данными: python -m app.database.seed"""
from sqlmodel import Session, select

from app.database.db import engine, init_db
from app.database.models import Category, Item, StockTransaction, Supplier


def seed_if_empty() -> bool:
    """Добавляет тестовые данные, только если таблица категорий пуста."""
    init_db()
    with Session(engine) as session:
        if session.exec(select(Category)).first():
            return False

        categories = [Category(name=n) for n in ("Электроника", "Продукты", "Одежда", "Инструменты")]
        suppliers = [
            Supplier(name="ТОО «АльфаТрейд»", phone="+7 701 000 00 01"),
            Supplier(name="ИП Сериков", phone="+7 702 000 00 02"),
            Supplier(name="ТОО «Астана-Опт»", phone="+7 707 000 00 03"),
        ]
        session.add_all(categories + suppliers)
        session.commit()
        for obj in categories + suppliers:
            session.refresh(obj)

        items = [
            Item(name="Ноутбук Lenovo", price=350000, quantity=10, category_id=categories[0].id, supplier_id=suppliers[0].id),
            Item(name="Смартфон Samsung", price=250000, quantity=25, category_id=categories[0].id, supplier_id=suppliers[0].id),
            Item(name="Мышь беспроводная", price=6500, quantity=80, category_id=categories[0].id, supplier_id=suppliers[2].id),
            Item(name="Рис, 1 кг", price=850, quantity=300, category_id=categories[1].id, supplier_id=suppliers[1].id),
            Item(name="Чай чёрный", price=1200, quantity=150, category_id=categories[1].id, supplier_id=suppliers[1].id),
            Item(name="Куртка зимняя", price=45000, quantity=40, category_id=categories[2].id, supplier_id=suppliers[2].id),
            Item(name="Дрель аккумуляторная", price=38000, quantity=15, category_id=categories[3].id, supplier_id=suppliers[0].id),
        ]
        session.add_all(items)
        session.commit()
        for it in items:
            session.refresh(it)

        session.add_all(
            StockTransaction(item_id=it.id, change=it.quantity, comment="Начальный приход")
            for it in items[:5]
        )
        session.commit()
        return True


if __name__ == "__main__":
    print("Данные добавлены" if seed_if_empty() else "БД уже содержит данные")
