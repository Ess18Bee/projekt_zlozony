from sqlalchemy import inspect, text
from app.models import db


def migrate_database() -> None:
    """Aktualizuje strukturę istniejącej bazy SQLite."""
    if db.engine.dialect.name != "sqlite":
        return

    inspector = inspect(db.engine)

    if not inspector.has_table("products"):
        return

    columns = {
        column["name"]
        for column in inspector.get_columns("products")
    }

    if "is_active" not in columns:
        with db.engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE products "
                    "ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"
                )
            )