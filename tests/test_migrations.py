from types import SimpleNamespace

from sqlalchemy import inspect, text

from app import create_app
from app.config import TestConfig
from app.models import db
from app.services import migrations


def test_migration_skips_non_sqlite_database(monkeypatch):
    fake_db = SimpleNamespace(
        engine=SimpleNamespace(
            dialect=SimpleNamespace(name="postgresql")
        )
    )

    monkeypatch.setattr(migrations, "db", fake_db)

    assert migrations.migrate_database() is None


def test_migration_skips_missing_products_table():
    app = create_app(TestConfig)

    with app.app_context():
        db.drop_all()

        migrations.migrate_database()

        assert not inspect(db.engine).has_table("products")

def test_migration_adds_is_active_to_existing_database(tmp_path):
    database_path = tmp_path / "legacy_storeflow.db"

    class MigrationTestConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = (
            f"sqlite:///{database_path.as_posix()}"
        )

    app = create_app(MigrationTestConfig)

    with app.app_context():
        with db.engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE products DROP COLUMN is_active")
            )

            connection.execute(
                text(
                    "INSERT INTO categories (id, name) "
                    "VALUES (1, 'Elektronika')"
                )
            )

            connection.execute(
                text(
                    "INSERT INTO suppliers (id, name) "
                    "VALUES (1, 'Dostawca testowy')"
                )
            )

            connection.execute(
                text(
                    "INSERT INTO products "
                    "(id, name, sku, quantity, min_quantity, "
                    "unit, category_id, supplier_id, created_at) "
                    "VALUES "
                    "(1, 'Monitor Dell', 'MON-001', 5, 0, "
                    "'szt.', 1, 1, CURRENT_TIMESTAMP)"
                )
            )

        columns_before = {
            column["name"]
            for column in inspect(db.engine).get_columns("products")
        }

        assert "is_active" not in columns_before

    migrated_app = create_app(MigrationTestConfig)

    with migrated_app.app_context():
        columns_after = {
            column["name"]
            for column in inspect(db.engine).get_columns("products")
        }

        assert "is_active" in columns_after

        migrations.migrate_database()

        with db.engine.connect() as connection:
            product = connection.execute(
                text(
                    "SELECT id, name, sku, quantity, is_active "
                    "FROM products WHERE id = 1"
                )
            ).one()

            count = connection.execute(
                text("SELECT COUNT(*) FROM products")
            ).scalar_one()

        assert product.id == 1
        assert product.name == "Monitor Dell"
        assert product.sku == "MON-001"
        assert product.quantity == 5
        assert product.is_active == 1
        assert count == 1