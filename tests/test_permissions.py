import pytest
from app import create_app
from app.config import TestConfig
from app.models import db, User


@pytest.fixture
def client():
    app = create_app(TestConfig)

    with app.app_context():
        admin = User(username="admin", role="admin")
        admin.set_password("Admin1234!")

        employee = User(username="employee", role="employee")
        employee.set_password("Employee1234!")

        db.session.add_all([admin, employee])
        db.session.commit()

    with app.test_client() as client:
        yield client


def test_admin_profile(client):
    client.post("/api/login", json={
        "username": "admin",
        "password": "Admin1234!"
    })

    response = client.get("/api/profile")

    assert response.status_code == 200
    assert response.get_json()["role"] == "admin"


def test_employee_profile(client):
    client.post("/api/login", json={
        "username": "employee",
        "password": "Employee1234!"
    })

    response = client.get("/api/profile")

    assert response.status_code == 200
    assert response.get_json()["role"] == "employee"


def test_profile_without_login(client):
    response = client.get("/api/profile")

    assert response.status_code == 401


def test_admin_access_users(client):
    client.post("/api/login", json={
        "username": "admin",
        "password": "Admin1234!"
    })

    response = client.get("/api/admin/users")

    assert response.status_code == 200
    assert len(response.get_json()) == 2

    for user in response.get_json():
        assert "password_hash" not in user
        assert "password" not in user


def test_employee_access_denied(client):
    client.post("/api/login", json={
        "username": "employee",
        "password": "Employee1234!"
    })

    response = client.get("/api/admin/users")

    assert response.status_code == 403
    assert response.get_json()["error"] == "Access denied"


def test_admin_endpoint_without_login(client):
    response = client.get("/api/admin/users")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"

def test_employee_cannot_escalate_privileges(client):
    response = client.post("/api/login", json={
        "username": "employee",
        "password": "Employee1234!",
        "role": "admin"
    })

    assert response.status_code == 200

    profile = client.get("/api/profile")

    assert profile.status_code == 200
    assert profile.get_json()["role"] == "employee"

    response = client.get("/api/admin/users")

    assert response.status_code == 403


def test_unknown_role_access_denied(client):
    with client.application.app_context():
        user = User(username="unknownrole", role="unknown")
        user.set_password("Test1234!")

        db.session.add(user)
        db.session.commit()

    response = client.post("/api/login", json={
        "username": "unknownrole",
        "password": "Test1234!"
    })

    assert response.status_code == 200
    assert client.get("/api/profile").status_code == 403
    assert client.get("/api/admin/users").status_code == 403


def test_admin_access_after_logout(client):
    response = client.post("/api/login", json={
        "username": "admin",
        "password": "Admin1234!"
    })

    assert response.status_code == 200
    assert client.get("/api/admin/users").status_code == 200
    assert client.post("/api/logout").status_code == 200
    assert client.get("/api/admin/users").status_code == 401