import pytest
from sqlalchemy.exc import IntegrityError
from app import create_app
from app.config import TestConfig
from app.models import db, User, Category, Supplier, Product, StockMovement


@pytest.fixture
def app_ctx():
    app = create_app(TestConfig)
    with app.app_context():
        admin = User(username="admin_int", role="admin")
        admin.set_password("Admin1234!")

        employee = User(username="worker_int", role="employee")
        employee.set_password("Worker1234!")

        category = Category(name="Elektronika", description="Akcesoria komputerowe")
        supplier = Supplier(
            name="Hurtownia Tech",
            email="kontakt@tech.pl",
            phone="+48 500 600 700",
        )

        db.session.add_all([admin, employee, category, supplier])
        db.session.commit()

        product = Product(
            name="Mysz bezprzewodowa",
            sku="MYSZ-001",
            quantity=10,
            min_quantity=3,
            unit="szt.",
            category_id=category.id,
            supplier_id=supplier.id,
        )
        db.session.add(product)
        db.session.commit()

        yield app


@pytest.fixture
def client(app_ctx):
    with app_ctx.test_client() as client:
        yield client


def test_models_relationships_and_stock_movements(app_ctx):
    user = User.query.filter_by(username="worker_int").first()
    product = Product.query.filter_by(name="Mysz bezprzewodowa").first()

    assert product.category.name == "Elektronika"
    assert product.supplier.name == "Hurtownia Tech"
    assert product.quantity == 10
    assert product.is_low_stock is False

    movement_in = StockMovement(
        product_id=product.id,
        user_id=user.id,
        movement_type="IN",
        quantity=5,
        note="Dostawa PZ-01",
    )
    product.quantity += 5
    db.session.add(movement_in)
    db.session.commit()

    movement_out = StockMovement(
        product_id=product.id,
        user_id=user.id,
        movement_type="OUT",
        quantity=12,
        note="Wydanie WZ-01",
    )
    product.quantity -= 12
    db.session.add(movement_out)
    db.session.commit()

    refreshed_product = db.session.get(Product, product.id)
    assert refreshed_product.quantity == 3
    assert refreshed_product.is_low_stock is True
    assert len(refreshed_product.movements) == 2
    assert len(user.movements) == 2
    assert refreshed_product.movements[0].movement_type == "IN"
    assert refreshed_product.movements[1].movement_type == "OUT"


def test_unique_constraints_on_user_and_category(app_ctx):
    duplicate_category = Category(name="Elektronika")
    db.session.add(duplicate_category)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    duplicate_user = User(username="admin_int", role="employee")
    duplicate_user.set_password("Secret123!")
    db.session.add(duplicate_user)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_end_to_end_admin_and_employee_session_flow(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    login_emp = client.post(
        "/api/login",
        json={"username": "worker_int", "password": "Worker1234!"},
    )
    assert login_emp.status_code == 200

    profile_emp = client.get("/api/profile")
    assert profile_emp.status_code == 200
    assert profile_emp.get_json()["role"] == "employee"
    assert client.get("/api/admin/users").status_code == 403

    assert client.post("/api/logout").status_code == 200
    assert client.get("/api/profile").status_code == 401

    login_admin = client.post(
        "/api/login",
        json={"username": "admin_int", "password": "Admin1234!"},
    )
    assert login_admin.status_code == 200

    users_resp = client.get("/api/admin/users")
    assert users_resp.status_code == 200
    usernames = {u["username"] for u in users_resp.get_json()}
    assert usernames == {"admin_int", "worker_int"}
