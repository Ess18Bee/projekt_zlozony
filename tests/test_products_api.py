import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.models import Category, Product, StockMovement, Supplier, User, db


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = "test-secret-key"


@pytest.fixture
def client():
    app = create_app(TestConfig)

    with app.app_context():
        yield app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture
def admin(client):
    user = User(username="admin_test", role="admin")
    user.set_password("Test1234!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def employee(client):
    user = User(username="employee_test", role="employee")
    user.set_password("Test1234!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def product_data(client):
    category = Category(name="Elektronika")
    supplier = Supplier(name="Dostawca testowy")

    db.session.add_all([category, supplier])
    db.session.commit()

    return {
        "name": "Monitor Dell",
        "sku": "MON-001",
        "category_id": category.id,
        "supplier_id": supplier.id,
    }


@pytest.fixture
def existing_product(client, product_data):
    product = Product(**product_data)
    db.session.add(product)
    db.session.commit()
    return product


def _login_as(client, user):
    with client.session_transaction() as session:
        session["_user_id"] = str(user.id)
        session["_fresh"] = True

def test_admin_can_create_product(client, admin, product_data):
    _login_as(client, admin)

    response = client.post("/api/products", json=product_data)

    assert response.status_code == 201

    data = response.get_json()

    assert data["message"] == "Product created successfully"
    assert data["product"]["name"] == product_data["name"]
    assert data["product"]["sku"] == product_data["sku"]
    assert data["product"]["category_id"] == product_data["category_id"]
    assert data["product"]["supplier_id"] == product_data["supplier_id"]
    assert data["product"]["quantity"] == 0
    assert data["product"]["is_active"] is True

    product = db.session.get(Product, data["product"]["id"])

    assert product is not None
    assert product.name == product_data["name"]
    assert product.sku == product_data["sku"]
    assert product.category_id == product_data["category_id"]
    assert product.supplier_id == product_data["supplier_id"]
    assert product.quantity == 0
    assert product.is_active is True

@pytest.mark.parametrize(
    "field, value, expected_error",
    [
        ("name", "", "Product name is required"),
        ("name", "   ", "Product name is required"),
        ("name", None, "Product name is required"),
        ("name", "A" * 151, "Product name is too long"),
        ("sku", "", "Product SKU is required"),
        ("sku", "   ", "Product SKU is required"),
        ("sku", None, "Product SKU is required"),
        ("sku", "A" * 51, "Product SKU is too long"),
        ("category_id", 0, "Invalid category ID"),
        ("category_id", "1", "Invalid category ID"),
        ("category_id", 9999, "Category not found"),
        ("supplier_id", 0, "Invalid supplier ID"),
        ("supplier_id", "1", "Invalid supplier ID"),
        ("supplier_id", 9999, "Supplier not found"),
    ],
)
def test_create_product_rejects_invalid_data(
    client, admin, product_data, field, value, expected_error
):
    _login_as(client, admin)

    product_data[field] = value

    response = client.post("/api/products", json=product_data)

    assert response.status_code == 400
    assert response.get_json()["error"] == expected_error
    assert Product.query.count() == 0

def test_create_product_rejects_duplicate_sku(
    client, admin, product_data, existing_product
):
    _login_as(client, admin)

    response = client.post("/api/products", json=product_data)

    assert response.status_code == 409
    assert response.get_json()["error"] == "Product SKU already exists"
    assert Product.query.count() == 1


def test_create_product_rejects_invalid_json(client, admin):
    _login_as(client, admin)

    response = client.post(
        "/api/products",
        data="invalid json",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid JSON data"
    assert Product.query.count() == 0


def test_employee_cannot_create_product(
    client, employee, product_data
):
    _login_as(client, employee)

    response = client.post("/api/products", json=product_data)

    assert response.status_code == 403
    assert response.get_json()["error"] == "Access denied"
    assert Product.query.count() == 0


def test_unauthenticated_user_cannot_create_product(
    client, product_data
):
    response = client.post("/api/products", json=product_data)

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"
    assert Product.query.count() == 0

def test_admin_can_update_product(
    client, admin, existing_product, product_data
):
    _login_as(client, admin)

    product_id = existing_product.id

    updated_data = {
        **product_data,
        "name": "Monitor Dell 27 cali",
        "sku": "MON-001-EDIT",
    }

    response = client.put(
        f"/api/products/{product_id}",
        json=updated_data,
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["message"] == "Product updated successfully"
    assert data["product"]["id"] == product_id
    assert data["product"]["name"] == updated_data["name"]
    assert data["product"]["sku"] == updated_data["sku"]
    assert data["product"]["is_active"] is True

    db.session.expire_all()
    product = db.session.get(Product, product_id)

    assert product.name == updated_data["name"]
    assert product.sku == updated_data["sku"]
    assert product.category_id == updated_data["category_id"]
    assert product.supplier_id == updated_data["supplier_id"]
    assert product.quantity == 0
    assert product.is_active is True
    assert Product.query.count() == 1

@pytest.mark.parametrize(
    "field, value, expected_error",
    [
        ("name", "", "Product name is required"),
        ("name", "   ", "Product name is required"),
        ("name", None, "Product name is required"),
        ("name", "A" * 151, "Product name is too long"),
        ("sku", "", "Product SKU is required"),
        ("sku", "   ", "Product SKU is required"),
        ("sku", None, "Product SKU is required"),
        ("sku", "A" * 51, "Product SKU is too long"),
        ("category_id", 0, "Invalid category ID"),
        ("category_id", "1", "Invalid category ID"),
        ("category_id", 9999, "Category not found"),
        ("supplier_id", 0, "Invalid supplier ID"),
        ("supplier_id", "1", "Invalid supplier ID"),
        ("supplier_id", 9999, "Supplier not found"),
    ],
)
def test_update_product_rejects_invalid_data(
    client, admin, existing_product, product_data,
    field, value, expected_error
):
    _login_as(client, admin)

    product_id = existing_product.id

    updated_data = {
        **product_data,
        field: value,
    }

    response = client.put(
        f"/api/products/{product_id}",
        json=updated_data,
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == expected_error

    db.session.expire_all()
    product = db.session.get(Product, product_id)

    assert product.name == product_data["name"]
    assert product.sku == product_data["sku"]
    assert product.category_id == product_data["category_id"]
    assert product.supplier_id == product_data["supplier_id"]
    assert product.is_active is True
    assert Product.query.count() == 1

def test_update_product_rejects_duplicate_sku(
    client, admin, existing_product, product_data
):
    _login_as(client, admin)

    second_product = Product(
        **{
            **product_data,
            "name": "Klawiatura Logitech",
            "sku": "KEY-001",
        }
    )
    db.session.add(second_product)
    db.session.commit()

    response = client.put(
        f"/api/products/{existing_product.id}",
        json={**product_data, "sku": "KEY-001"},
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == "Product SKU already exists"
    assert existing_product.sku == product_data["sku"]
    assert Product.query.count() == 2


def test_update_product_rejects_invalid_json(
    client, admin, existing_product
):
    _login_as(client, admin)

    response = client.put(
        f"/api/products/{existing_product.id}",
        data="invalid json",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid JSON data"


def test_update_product_not_found(client, admin, product_data):
    _login_as(client, admin)

    response = client.put(
        "/api/products/9999",
        json=product_data,
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Product not found"


def test_employee_cannot_update_product(
    client, employee, existing_product, product_data
):
    _login_as(client, employee)

    response = client.put(
        f"/api/products/{existing_product.id}",
        json={**product_data, "name": "Unauthorized change"},
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "Access denied"
    assert existing_product.name == product_data["name"]


def test_unauthenticated_user_cannot_update_product(
    client, existing_product, product_data
):
    response = client.put(
        f"/api/products/{existing_product.id}",
        json={**product_data, "name": "Unauthorized change"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"
    assert existing_product.name == product_data["name"]


def test_admin_can_change_category_and_supplier(
    client, admin, existing_product, product_data
):
    _login_as(client, admin)

    category = Category(name="Akcesoria komputerowe")
    supplier = Supplier(name="Nowy dostawca")

    db.session.add_all([category, supplier])
    db.session.commit()

    product_id = existing_product.id

    response = client.put(
        f"/api/products/{product_id}",
        json={
            **product_data,
            "category_id": category.id,
            "supplier_id": supplier.id,
        },
    )

    assert response.status_code == 200

    db.session.expire_all()
    product = db.session.get(Product, product_id)

    assert product.category_id == category.id
    assert product.supplier_id == supplier.id
    assert product.sku == product_data["sku"]
    assert Product.query.count() == 1

def test_admin_can_withdraw_product(
    client, admin, existing_product
):
    _login_as(client, admin)

    product_id = existing_product.id

    response = client.delete(f"/api/products/{product_id}")

    assert response.status_code == 200

    data = response.get_json()

    assert data["message"] == "Product withdrawn successfully"
    assert data["product"]["id"] == product_id
    assert data["product"]["is_active"] is False

    db.session.expire_all()
    product = db.session.get(Product, product_id)

    assert product is not None
    assert product.is_active is False
    assert Product.query.count() == 1


def test_withdraw_product_preserves_stock_history(
    client, admin, existing_product
):
    _login_as(client, admin)

    product_id = existing_product.id

    existing_product.quantity = 5

    movement = StockMovement(
        product_id=product_id,
        user_id=admin.id,
        movement_type="IN",
        quantity=5,
        note="Test US-06",
    )

    db.session.add(movement)
    db.session.commit()

    movement_id = movement.id

    response = client.delete(f"/api/products/{product_id}")

    assert response.status_code == 200

    db.session.expire_all()

    product = db.session.get(Product, product_id)
    saved_movement = db.session.get(StockMovement, movement_id)

    assert product is not None
    assert product.is_active is False
    assert product.quantity == 5

    assert saved_movement is not None
    assert saved_movement.product_id == product_id
    assert saved_movement.user_id == admin.id
    assert saved_movement.movement_type == "IN"
    assert saved_movement.quantity == 5
    assert saved_movement.note == "Test US-06"
    assert StockMovement.query.count() == 1


def test_withdrawn_product_is_hidden_from_active_list(
    client, admin, existing_product
):
    _login_as(client, admin)

    product_name = existing_product.name
    product_sku = existing_product.sku

    response = client.delete(
        f"/api/products/{existing_product.id}"
    )

    assert response.status_code == 200

    response = client.get("/products")

    assert response.status_code == 200

    html = response.data.decode("utf-8")

    assert product_name not in html
    assert product_sku not in html
    assert Product.query.count() == 1

def test_cannot_withdraw_product_twice(
    client, admin, existing_product
):
    _login_as(client, admin)

    product_id = existing_product.id

    first_response = client.delete(f"/api/products/{product_id}")
    assert first_response.status_code == 200

    second_response = client.delete(f"/api/products/{product_id}")

    assert second_response.status_code == 404
    assert second_response.get_json()["error"] == "Product not found"
    assert Product.query.count() == 1
    assert existing_product.is_active is False


def test_cannot_update_withdrawn_product(
    client, admin, existing_product, product_data
):
    _login_as(client, admin)

    existing_product.is_active = False
    db.session.commit()

    response = client.put(
        f"/api/products/{existing_product.id}",
        json={**product_data, "name": "New product name"},
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "Product not found"
    assert existing_product.name == product_data["name"]
    assert existing_product.is_active is False


def test_withdraw_product_not_found(client, admin):
    _login_as(client, admin)

    response = client.delete("/api/products/9999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Product not found"


def test_employee_cannot_withdraw_product(
    client, employee, existing_product
):
    _login_as(client, employee)

    response = client.delete(
        f"/api/products/{existing_product.id}"
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "Access denied"

    db.session.refresh(existing_product)

    assert existing_product.is_active is True


def test_unauthenticated_user_cannot_withdraw_product(
    client, existing_product
):
    response = client.delete(
        f"/api/products/{existing_product.id}"
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Authentication required"

    db.session.refresh(existing_product)

    assert existing_product.is_active is True

def test_create_product_handles_integrity_error(
    client, admin, product_data, monkeypatch
):
    _login_as(client, admin)

    def fail_commit():
        raise IntegrityError(
            "INSERT", {}, Exception("Simulated database error")
        )

    monkeypatch.setattr(db.session, "commit", fail_commit)

    response = client.post(
        "/api/products",
        json=product_data,
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == (
        "Product could not be saved"
    )
    assert Product.query.count() == 0


def test_update_product_handles_integrity_error(
    client, admin, existing_product, product_data, monkeypatch
):
    _login_as(client, admin)

    product_id = existing_product.id

    def fail_commit():
        raise IntegrityError(
            "UPDATE", {}, Exception("Simulated database error")
        )

    monkeypatch.setattr(db.session, "commit", fail_commit)

    response = client.put(
        f"/api/products/{product_id}",
        json={
            **product_data,
            "name": "New product name",
            "sku": "NEW-001",
        },
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == (
        "Product could not be updated"
    )

    db.session.expire_all()
    product = db.session.get(Product, product_id)

    assert product.name == product_data["name"]
    assert product.sku == product_data["sku"]
    assert Product.query.count() == 1