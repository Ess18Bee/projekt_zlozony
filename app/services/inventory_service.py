from sqlalchemy.orm import joinedload
from app.models import Product, StockMovement, db


class InventoryError(Exception):
    """Bazowy wyjątek operacji magazynowych."""


class ProductNotFoundError(InventoryError):
    """Wyjątek rzucany, gdy produkt o podanym ID nie istnieje."""


class InvalidQuantityError(InventoryError):
    """Wyjątek rzucany przy nieprawidłowej ilości towaru (<= 0)."""


class InsufficientStockError(InventoryError):
    """Wyjątek rzucany przy próbie wydania większej ilości niż dostępny stan."""


def _validate_quantity(quantity: int) -> None:
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise InvalidQuantityError("Ilość towaru musi być dodatnią liczbą całkowitą.")


def register_stock_in(
    product_id: int,
    quantity: int,
    user_id: int,
    note: str | None = None,
) -> StockMovement:
    """Rejestruje przyjęcie towaru na magazyn (PZ) i zwiększa stan produktu."""
    _validate_quantity(quantity)

    product = db.session.get(Product, product_id)
    if product is None:
        raise ProductNotFoundError(f"Produkt o ID {product_id} nie istnieje.")

    cleaned_note = note.strip() if isinstance(note, str) and note.strip() else None

    movement = StockMovement(
        product_id=product.id,
        user_id=user_id,
        movement_type="IN",
        quantity=quantity,
        note=cleaned_note,
    )
    product.quantity += quantity

    db.session.add(movement)
    db.session.commit()
    return movement


def register_stock_out(
    product_id: int,
    quantity: int,
    user_id: int,
    note: str | None = None,
) -> StockMovement:
    """Rejestruje wydanie towaru z magazynu (WZ) po sprawdzeniu dostępnego stanu."""
    _validate_quantity(quantity)

    product = db.session.get(Product, product_id)
    if product is None:
        raise ProductNotFoundError(f"Produkt o ID {product_id} nie istnieje.")

    if product.quantity < quantity:
        raise InsufficientStockError(
            f"Niewystarczający stan magazynowy (dostępne: {product.quantity}, żądane: {quantity})."
        )

    cleaned_note = note.strip() if isinstance(note, str) and note.strip() else None

    movement = StockMovement(
        product_id=product.id,
        user_id=user_id,
        movement_type="OUT",
        quantity=quantity,
        note=cleaned_note,
    )
    product.quantity -= quantity

    db.session.add(movement)
    db.session.commit()
    return movement


def get_current_stock(only_low_stock: bool = False) -> list[Product]:
    """Zwraca aktualne stany magazynowe produktów (opcjonalnie tylko niskie stany)."""
    products = (
        Product.query.options(
            joinedload(Product.category),
            joinedload(Product.supplier),
        )
        .order_by(Product.name.asc())
        .all()
    )
    if only_low_stock:
        return [p for p in products if p.is_low_stock]
    return products


def get_stock_movements(
    product_id: int | None = None,
    movement_type: str | None = None,
) -> list[StockMovement]:
    """Pobiera historię ruchów magazynowych PZ/WZ posortowaną od najnowszych."""
    query = StockMovement.query.options(
        joinedload(StockMovement.product),
        joinedload(StockMovement.user),
    )

    if product_id is not None:
        query = query.filter(StockMovement.product_id == product_id)

    if movement_type is not None:
        normalized_type = movement_type.strip().upper()
        if normalized_type in ("IN", "OUT"):
            query = query.filter(StockMovement.movement_type == normalized_type)

    return query.order_by(StockMovement.created_at.desc(), StockMovement.id.desc()).all()
