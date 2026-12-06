import pytest
from app import create_app
from app.models import Category, Product, Supplier, User, db


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = "test-secret-key"


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _login_as(client, username="magazynier", role="employee"):
    user = User(username=username, role=role)
    user.set_password("Haslo123!")
    db.session.add(user)
    db.session.commit()

    with client.session_transaction() as sess:
        sess["_user_id"] = str(user.id)
        sess["_fresh"] = True
    return user


def test_products_redirects_unauthenticated_user_to_login(client):
    response = client.get("/products")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_products_displays_real_sqlite_data_and_preserves_session_ui(client):
    _login_as(client)

    category = Category(name="Nabiał")
    supplier = Supplier(name="Mleczarnia Lokalna")
    db.session.add_all([category, supplier])
    db.session.commit()

    p1 = Product(
        name="Mleko 3.2%",
        sku="MLK-01",
        quantity=3,
        min_quantity=10,
        unit="szt.",
        category_id=category.id,
        supplier_id=supplier.id,
    )
    p2 = Product(
        name="Masło ekstra",
        sku="MSL-02",
        quantity=25,
        min_quantity=5,
        unit="szt.",
        category_id=category.id,
        supplier_id=supplier.id,
    )
    db.session.add_all([p1, p2])
    db.session.commit()

    response = client.get("/products")
    html = response.data.decode("utf-8")

    assert response.status_code == 200
    assert 'id="logoutButton"' in html
    assert "/api/profile" in html
    assert "/api/logout" in html
    assert "Mleko 3.2%" in html
    assert "MLK-01" in html
    assert "Niski stan" in html
    assert "Masło ekstra" in html
    assert "W normie" in html


def test_products_empty_database_message(client):
    _login_as(client)

    response = client.get("/products")
    html = response.data.decode("utf-8")

    assert response.status_code == 200
    assert "Brak produktów w bazie danych SQLite." in html