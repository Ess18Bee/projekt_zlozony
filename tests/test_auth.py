import pytest
from app import create_app
from app.config import TestConfig
from app.models import db, User


@pytest.fixture
def client():
    app = create_app(TestConfig)

    with app.app_context():
        user = User(
            username="testuser",
            role="employee"
        )
        user.set_password("Test1234!")

        db.session.add(user)
        db.session.commit()

    with app.test_client() as client:
        yield client


def test_login_success(client):
    response = client.post("/api/login", json={
        "username": "testuser",
        "password": "Test1234!"
    })

    assert response.status_code == 200
    assert response.get_json()["message"] == "Login successful"


def test_login_wrong_password(client):
    response = client.post("/api/login", json={
        "username": "testuser",
        "password": "wrongpassword"
    })

    assert response.status_code == 401


def test_login_unknown_user(client):
    response = client.post("/api/login", json={
        "username": "unknown",
        "password": "Test1234!"
    })

    assert response.status_code == 401


def test_login_missing_data(client):
    response = client.post("/api/login", json={})

    assert response.status_code == 400


def test_logout_success(client):
    client.post("/api/login", json={
        "username": "testuser",
        "password": "Test1234!"
    })

    response = client.post("/api/logout")

    assert response.status_code == 200
    assert response.get_json()["message"] == "Logout successful"


def test_logout_without_login(client):
    response = client.post("/api/logout")

    assert response.status_code == 401


def test_session_after_logout(client):
    client.post("/api/login", json={
        "username": "testuser",
        "password": "Test1234!"
    })

    client.post("/api/logout")

    response = client.post("/api/logout")

    assert response.status_code == 401


def test_password_hashing():
    user = User(
        username="testuser",
        role="employee"
    )
    user.set_password("Test1234!")

    assert user.password_hash != "Test1234!"
    assert user.check_password("Test1234!")
    assert not user.check_password("wrongpassword")


def test_login_empty_credentials(client):
    response = client.post("/api/login", json={
        "username": "",
        "password": ""
    })

    assert response.status_code == 400


def test_login_invalid_json(client):
    response = client.post("/api/login", json=["invalid"])

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid JSON data"


@pytest.mark.parametrize("username,password", [
    (123, "Test1234!"),
    ("testuser", 123),
    (None, "Test1234!"),
    ("testuser", None),
    ("", "Test1234!"),
    ("testuser", "")
])
def test_login_invalid_credentials_types(client, username, password):
    response = client.post("/api/login", json={
        "username": username,
        "password": password
    })

    assert response.status_code == 400
    assert response.get_json()["error"] == "Username and password required"


def test_login_without_json(client):
    response = client.post("/api/login")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid JSON data"


def test_failed_login_does_not_create_session(client):
    response = client.post("/api/login", json={
        "username": "testuser",
        "password": "wrongpassword"
    })

    assert response.status_code == 401

    response = client.get("/api/profile")

    assert response.status_code == 401


def test_protected_endpoint_after_logout(client):
    response = client.post("/api/login", json={
        "username": "testuser",
        "password": "Test1234!"
    })

    assert response.status_code == 200
    assert client.get("/api/profile").status_code == 200
    assert client.post("/api/logout").status_code == 200
    assert client.get("/api/profile").status_code == 401