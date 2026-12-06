from sqlalchemy.orm import joinedload
from app.models import Product


def get_all_products() -> list[Product]:
    """Pobiera wszystkie produkty z bazy SQLite posortowane alfabetycznie."""
    return (
        Product.query.options(
            joinedload(Product.category),
            joinedload(Product.supplier),
        )
        .order_by(Product.name.asc())
        .all()
    )