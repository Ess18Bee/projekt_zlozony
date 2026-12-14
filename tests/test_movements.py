import pytest
from app import create_app
from app.config import TestConfig
from app.models import Category, Product, Supplier, User, db
from app.services.inventory_service import (
    InsufficientStockError,
    InvalidQuantityError,
    ProductNotFoundError,
    get_current_stock,
    get_stock_movements,
    register_stock_in,
    register_stock_out,
)


@pytest.fixture
def app_ctx():
    app = create_app(TestConfig)
    with app.app_context():
        admin = User(username="admin_s2", role="admin")
        admin.set_password("Admin1234!")

        worker = User(username="worker_s2", role="employee")
        worker.set_password("Worker1234!")

        cat = Category(name="Napoje")
        sup = Supplier(name="Hurtownia Centrum")
        db.session.add_all([admin, worker, cat, sup])
        db.session.commit()

        prod_ok = Product(
            name="Woda mineralna 1.5L",
            sku="WOD-15",
            quantity=20,
            min_quantity=5,
            unit="szt.",
            category_id=cat.id,
            supplier_id=sup.id,
        )
        prod_low = Product(
            name="Sok jabłkowy 1L",
            sku="SOK-10",
            quantity=3,
            min_quantity=5,
            unit="szt.",
            category_id=cat.id,
            supplier_id=sup.id,
        )
        db.session.add_all([prod_ok, prod_low])
        db.session.commit()

        yield app


@pytest.fixture
def client(app_ctx):
    with app_ctx.test_client() as client:
        yield client


def test_service_stock_in_and_out_lifecycle(app_ctx):
    worker = User.query.filter_by(username="worker_s2").first()
    product = Product.query.filter_by(sku="WOD-15").first()

    # Przyjęcie PZ (+15)
    mv_in = register_stock_in(product.id, 15, worker.id, note="  Dostawa poranna  ")
    assert mv_in.movement_type == "IN"
    assert mv_in.quantity == 15
    assert mv_in.note == "Dostawa poranna"
    assert db.session.get(Product, product.id).quantity == 35

    # Wydanie WZ (-10)
    mv_out = register_stock_out(product.id, 10, worker.id, note="Sprzedaż detaliczna")
    assert mv_out.movement_type == "OUT"
    assert mv_out.quantity == 10
    assert db.session.get(Product, product.id).quantity == 25

    # Historia ruchów
    all_movements = get_stock_movements(product_id=product.id)
    assert len(all_movements) == 2
    assert len(get_stock_movements(movement_type="IN")) == 1
    assert len(get_stock_movements(movement_type="OUT")) == 1


def test_service_validation_and_insufficient_stock_errors(app_ctx):
    worker = User.query.filter_by(username="worker_s2").first()
    product = Product.query.filter_by(sku="SOK-10").first()

    with pytest.raises(InvalidQuantityError):
        register_stock_in(product.id, 0, worker.id)

    with pytest.raises(InvalidQuantityError):
        register_stock_out(product.id, -5, worker.id)

    with pytest.raises(InvalidQuantityError):
        register_stock_in(product.id, True, worker.id)

    with pytest.raises(ProductNotFoundError):
        register_stock_in(99999, 5, worker.id)

    with pytest.raises(ProductNotFoundError):
        register_stock_out(99999, 5, worker.id)

    # Próba wydania 4 szt., gdy na stanie są tylko 3 szt.
    with pytest.raises(InsufficientStockError):
        register_stock_out(product.id, 4, worker.id)

    assert db.session.get(Product, product.id).quantity == 3


def test_service_current_stock_and_low_stock_filter(app_ctx):
    all_stock = get_current_stock()
    assert len(all_stock) == 2

    low_stock = get_current_stock(only_low_stock=True)
    assert len(low_stock) == 1
    assert low_stock[0].sku == "SOK-10"


def test_api_movements_pz_wz_and_stock_endpoints(client):
    # Brak autoryzacji -> 401
    assert client.post("/api/movements/in", json={"product_id": 1, "quantity": 5}).status_code == 401
    assert client.post("/api/movements/out", json={"product_id": 1, "quantity": 5}).status_code == 401
    assert client.get("/api/stock").status_code == 401
    assert client.get("/api/movements").status_code == 401

    # Logowanie pracownika
    login_resp = client.post(
        "/api/login",
        json={"username": "worker_s2", "password": "Worker1234!"},
    )
    assert login_resp.status_code == 200

    # Nieprawidłowe payloady JSON
    assert client.post("/api/movements/in", data="bad", content_type="application/json").status_code == 400
    assert client.post("/api/movements/in", json={"product_id": "abc", "quantity": 5}).status_code == 400
    assert client.post("/api/movements/in", json={"product_id": 1, "quantity": 5, "note": 123}).status_code == 400

    # Nieistniejący produkt -> 404
    assert client.post("/api/movements/in", json={"product_id": 9999, "quantity": 5}).status_code == 404
    assert client.post("/api/movements/out", json={"product_id": 9999, "quantity": 5}).status_code == 404

    # Poprawne przyjęcie PZ
    pz_resp = client.post(
        "/api/movements/in",
        json={"product_id": 1, "quantity": 10, "note": "PZ-2026/01"},
    )
    assert pz_resp.status_code == 201
    assert pz_resp.get_json()["movement"]["current_stock"] == 30

    # Poprawne wydanie WZ
    wz_resp = client.post(
        "/api/movements/out",
        json={"product_id": 1, "quantity": 26, "note": "WZ-2026/01"},
    )
    assert wz_resp.status_code == 201
    assert wz_resp.get_json()["movement"]["current_stock"] == 4

    # Próba wydania ponad stan -> 400
    over_wz = client.post(
        "/api/movements/out",
        json={"product_id": 1, "quantity": 10},
    )
    assert over_wz.status_code == 400
    assert "Niewystarczający stan" in over_wz.get_json()["error"]

    # Sprawdzenie aktualnych stanów (/api/stock i /api/stock?low_stock=true)
    stock_resp = client.get("/api/stock")
    assert stock_resp.status_code == 200
    assert len(stock_resp.get_json()) == 2

    low_resp = client.get("/api/stock?low_stock=true")
    assert low_resp.status_code == 200
    assert len(low_resp.get_json()) == 2  # oba produkty spadły poniżej min_quantity (4 <= 5 oraz 3 <= 5)

    # Historia ruchów (/api/movements)
    bad_filter = client.get("/api/movements?product_id=abc")
    assert bad_filter.status_code == 400

    history_resp = client.get("/api/movements?product_id=1")
    assert history_resp.status_code == 200
    assert len(history_resp.get_json()) == 2
