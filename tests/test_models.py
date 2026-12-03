import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from app import create_app
from app.models import Category, Product, StockMovement, Supplier, User, db


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = "test-secret-key"


@pytest.fixture
def app_ctx():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def test_user_creation_password_and_login_mixin(app_ctx):
    user = User(username="jan_kowalski", role="admin")
    user.set_password("TajneHaslo123!")
    db.session.add(user)
    db.session.commit()

    saved_user = User.query.filter_by(username="jan_kowalski").first()
    assert saved_user is not None
    assert saved_user.role == "admin"
    assert saved_user.is_authenticated is True
    assert saved_user.get_id() == str(saved_user.id)
    assert saved_user.password_hash != "TajneHaslo123!"
    assert saved_user.check_password("TajneHaslo123!") is True
    assert saved_user.check_password("ZleHaslo") is False


def test_unique_username_constraint(app_ctx):
    u1 = User(username="pracownik1", role="employee")
    u1.set_password("haslo1")
    u2 = User(username="pracownik1", role="employee")
    u2.set_password("haslo2")

    db.session.add(u1)
    db.session.commit()

    db.session.add(u2)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_product_relationships_and_low_stock(app_ctx):
    category = Category(name="Napoje", description="Napoje bezalkoholowe")
    supplier = Supplier(
        name="Hurtownia Alfa", email="kontakt@alfa.pl", phone="123456789"
    )
    db.session.add_all([category, supplier])
    db.session.commit()

    product = Product(
        name="Woda mineralna 1.5L",
        sku="WOD-15",
        quantity=5,
        min_quantity=10,
        unit="szt.",
        category_id=category.id,
        supplier_id=supplier.id,
    )
    db.session.add(product)
    db.session.commit()

    saved = Product.query.filter_by(sku="WOD-15").first()
    assert saved is not None
    assert saved.category.name == "Napoje"
    assert saved.supplier.name == "Hurtownia Alfa"
    assert saved.is_low_stock is True
    assert len(category.products) == 1
    assert len(supplier.products) == 1


def test_stock_movement_persistence_and_relations(app_ctx):
    user = User(username="magazynier", role="employee")
    user.set_password("haslo123")
    category = Category(name="Pieczywo")
    supplier = Supplier(name="Piekarnia Miejska")
    db.session.add_all([user, category, supplier])
    db.session.commit()

    product = Product(
        name="Chleb żytni",
        quantity=20,
        min_quantity=5,
        category_id=category.id,
        supplier_id=supplier.id,
    )
    db.session.add(product)
    db.session.commit()

    movement_in = StockMovement(
        product_id=product.id,
        user_id=user.id,
        movement_type="IN",
        quantity=15,
        note="Dostawa poranna",
    )
    movement_out = StockMovement(
        product_id=product.id,
        user_id=user.id,
        movement_type="OUT",
        quantity=4,
        note="Sprzedaż dzienna",
    )
    db.session.add_all([movement_in, movement_out])
    db.session.commit()

    saved_product = db.session.get(Product, product.id)
    assert len(saved_product.movements) == 2
    assert len(user.movements) == 2
    assert saved_product.movements[0].movement_type == "IN"
    assert saved_product.movements[1].quantity == 4


def test_foreign_key_and_check_constraints(app_ctx):
    invalid_product = Product(
        name="Produkt widmo",
        quantity=10,
        category_id=999,
        supplier_id=999,
    )
    db.session.add(invalid_product)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_model_representations():
    user = User(username="jan", role="admin")
    category = Category(name="Napoje")
    supplier = Supplier(name="Alfa")
    product = Product(name="Woda", quantity=10)
    movement = StockMovement(movement_type="IN", quantity=5)

    assert repr(user) == "<User jan (admin)>"
    assert repr(category) == "<Category Napoje>"
    assert repr(supplier) == "<Supplier Alfa>"
    assert repr(product) == "<Product Woda (qty=10)>"
    assert repr(movement) == "<StockMovement IN qty=5>"