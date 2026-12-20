
import pytest

from app import create_app
from app.config import Config
from app.models import db, User


@pytest.fixture
def client():
    class TestConfig(Config):
        TESTING = True
        SECRET_KEY = "storeflow-test-only-secret"
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"

    app = create_app(TestConfig)

    with app.app_context():
        user = User(username="web_test", role="employee")
        user.set_password("Test1234!")
        db.session.add(user)
        db.session.commit()

        yield app.test_client()

        db.session.remove()
        db.drop_all()


def test_login_page(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"Logowanie do StoreFlow" in response.data


def test_products_requires_login(client):
    response = client.get("/products")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_and_products_page(client):
    response = client.post(
        "/api/login",
        json={
            "username": "web_test",
            "password": "Test1234!"
        }
    )

    assert response.status_code == 200

    response = client.get("/products")

    assert response.status_code == 200
    assert b"Stan magazynowy" in response.data


def test_invalid_login(client):
    response = client.post(
        "/api/login",
        json={
            "username": "web_test",
            "password": "zle_haslo"
        }
    )

    assert response.status_code == 401


def test_logout_blocks_products(client):
    client.post(
        "/api/login",
        json={
            "username": "web_test",
            "password": "Test1234!"
        }
    )

    response = client.post("/api/logout")
    assert response.status_code == 200

    response = client.get("/products")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]



def test_product_edit_requires_login(client):
    response = client.get("/products/1/edit")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_product_edit_forbidden_for_employee(client):
    client.post(
        "/api/login",
        json={
            "username": "web_test",
            "password": "Test1234!"
        }
    )

    response = client.get("/products/1/edit")

    assert response.status_code == 403


def test_product_edit_returns_404_for_missing_product(client):
    from app.models import User

    with client.application.app_context():
        admin = User(username="web_admin", role="admin")
        admin.set_password("Test1234!")
        db.session.add(admin)
        db.session.commit()

    client.post(
        "/api/login",
        json={
            "username": "web_admin",
            "password": "Test1234!"
        }
    )

    response = client.get("/products/99999/edit")

    assert response.status_code == 404

