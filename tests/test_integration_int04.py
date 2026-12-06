
import pytest
from app import create_app
from app.config import TestConfig
from app.models import db, User


@pytest.fixture
def app():
    application = create_app(TestConfig)

    with application.app_context():
        admin = User(username="integration_admin", role="admin")
        admin.set_password("Admin1234!")

        employee = User(username="integration_employee", role="employee")
        employee.set_password("Employee1234!")

        db.session.add_all([admin, employee])
        db.session.commit()

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.mark.parametrize("username,password,role,admin_status", [
    ("integration_admin", "Admin1234!", "admin", 200),
    ("integration_employee", "Employee1234!", "employee", 403),
])
def test_complete_authorization_flow(
    client, username, password, role, admin_status
):
    # Access before login
    response = client.get("/products")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/admin/users").status_code == 401

    # Login
    response = client.post("/api/login", json={
        "username": username,
        "password": password
    })

    assert response.status_code == 200

    # Access to frontend
    response = client.get("/products")
    assert response.status_code == 200

    # Session and user profile
    response = client.get("/api/profile")
    assert response.status_code == 200
    assert response.get_json()["username"] == username
    assert response.get_json()["role"] == role

    # Role-based authorization
    response = client.get("/api/admin/users")
    assert response.status_code == admin_status

    # Logout
    response = client.post("/api/logout")
    assert response.status_code == 200

    # Access after logout
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/admin/users").status_code == 401

    response = client.get("/products")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

    assert client.post("/api/logout").status_code == 401


def test_independent_user_sessions(app):
    admin_client = app.test_client()
    employee_client = app.test_client()
    anonymous_client = app.test_client()

    response = admin_client.post("/api/login", json={
        "username": "integration_admin",
        "password": "Admin1234!"
    })
    assert response.status_code == 200

    response = employee_client.post("/api/login", json={
        "username": "integration_employee",
        "password": "Employee1234!"
    })
    assert response.status_code == 200

    assert admin_client.get("/api/profile").get_json()["role"] == "admin"
    assert employee_client.get("/api/profile").get_json()["role"] == "employee"

    assert admin_client.get("/api/admin/users").status_code == 200
    assert employee_client.get("/api/admin/users").status_code == 403
    assert anonymous_client.get("/api/profile").status_code == 401

    # Admin logout must not affect employee session
    assert admin_client.post("/api/logout").status_code == 200
    assert admin_client.get("/api/profile").status_code == 401

    assert employee_client.get("/api/profile").status_code == 200
    assert employee_client.get("/products").status_code == 200
    assert employee_client.get("/api/admin/users").status_code == 403

    assert employee_client.post("/api/logout").status_code == 200
    assert employee_client.get("/api/profile").status_code == 401


def test_session_navigation(client):
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

    response = client.post("/api/login", json={
        "username": "integration_employee",
        "password": "Employee1234!"
    })
    assert response.status_code == 200

    for path in ["/", "/login"]:
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"] == "/products"

    for _ in range(3):
        assert client.get("/products").status_code == 200
        assert client.get("/api/profile").status_code == 200

    assert client.post("/api/logout").status_code == 200

    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

    assert client.get("/login").status_code == 200
