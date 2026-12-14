from flask import Blueprint, jsonify, request
from flask_login import current_user
from app.services.inventory_service import (
    InsufficientStockError,
    InvalidQuantityError,
    ProductNotFoundError,
    get_current_stock,
    get_stock_movements,
    register_stock_in,
    register_stock_out,
)
from app.services.permissions import role_required

movements_bp = Blueprint("movements", __name__)


def _serialize_movement(movement) -> dict:
    return {
        "id": movement.id,
        "product_id": movement.product_id,
        "product_name": movement.product.name if movement.product else None,
        "user_id": movement.user_id,
        "username": movement.user.username if movement.user else None,
        "movement_type": movement.movement_type,
        "quantity": movement.quantity,
        "note": movement.note,
        "current_stock": movement.product.quantity if movement.product else None,
        "created_at": movement.created_at.isoformat() if movement.created_at else None,
    }


def _parse_movement_payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, None, None, (jsonify({"error": "Invalid JSON data"}), 400)

    product_id = data.get("product_id")
    quantity = data.get("quantity")
    note = data.get("note")

    if isinstance(product_id, bool) or not isinstance(product_id, int):
        return None, None, None, (jsonify({"error": "Valid product_id is required"}), 400)

    if note is not None and not isinstance(note, str):
        return None, None, None, (jsonify({"error": "Note must be a string"}), 400)

    return product_id, quantity, note, None


@movements_bp.route("/movements/in", methods=["POST"])
@role_required("admin", "employee")
def create_stock_in():
    product_id, quantity, note, error_response = _parse_movement_payload()
    if error_response:
        return error_response

    try:
        movement = register_stock_in(
            product_id=product_id,
            quantity=quantity,
            user_id=current_user.id,
            note=note,
        )
    except ProductNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except InvalidQuantityError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({
        "message": "Przyjęcie towaru (PZ) zostało zarejestrowane.",
        "movement": _serialize_movement(movement),
    }), 201


@movements_bp.route("/movements/out", methods=["POST"])
@role_required("admin", "employee")
def create_stock_out():
    product_id, quantity, note, error_response = _parse_movement_payload()
    if error_response:
        return error_response

    try:
        movement = register_stock_out(
            product_id=product_id,
            quantity=quantity,
            user_id=current_user.id,
            note=note,
        )
    except ProductNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except (InvalidQuantityError, InsufficientStockError) as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({
        "message": "Wydanie towaru (WZ) zostało zarejestrowane.",
        "movement": _serialize_movement(movement),
    }), 201


@movements_bp.route("/movements", methods=["GET"])
@role_required("admin", "employee")
def list_movements():
    raw_product_id = request.args.get("product_id")
    movement_type = request.args.get("type")

    product_id = None
    if raw_product_id is not None:
        try:
            product_id = int(raw_product_id)
        except ValueError:
            return jsonify({"error": "product_id must be an integer"}), 400

    movements = get_stock_movements(
        product_id=product_id,
        movement_type=movement_type,
    )
    return jsonify([_serialize_movement(m) for m in movements]), 200


@movements_bp.route("/stock", methods=["GET"])
@role_required("admin", "employee")
def list_current_stock():
    only_low_stock = request.args.get("low_stock", "false").lower() == "true"
    products = get_current_stock(only_low_stock=only_low_stock)

    return jsonify([
        {
            "id": p.id,
            "name": p.name,
            "sku": p.sku,
            "quantity": p.quantity,
            "min_quantity": p.min_quantity,
            "unit": p.unit,
            "is_low_stock": p.is_low_stock,
            "category": p.category.name if p.category else None,
            "supplier": p.supplier.name if p.supplier else None,
        }
        for p in products
    ]), 200
