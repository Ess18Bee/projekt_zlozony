from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.models import Category, Product, Supplier, db
from app.services.permissions import role_required


products_bp = Blueprint("products", __name__)


@products_bp.route("/products", methods=["POST"])
@role_required("admin")
def create_product():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    name = data.get("name")
    sku = data.get("sku")
    category_id = data.get("category_id")
    supplier_id = data.get("supplier_id")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Product name is required"}), 400

    if not isinstance(sku, str) or not sku.strip():
        return jsonify({"error": "Product SKU is required"}), 400

    name = name.strip()
    sku = sku.strip()

    if len(name) > 150:
        return jsonify({"error": "Product name is too long"}), 400

    if len(sku) > 50:
        return jsonify({"error": "Product SKU is too long"}), 400

    if type(category_id) is not int or category_id <= 0:
        return jsonify({"error": "Invalid category ID"}), 400

    if type(supplier_id) is not int or supplier_id <= 0:
        return jsonify({"error": "Invalid supplier ID"}), 400

    if db.session.get(Category, category_id) is None:
        return jsonify({"error": "Category not found"}), 400

    if db.session.get(Supplier, supplier_id) is None:
        return jsonify({"error": "Supplier not found"}), 400

    if Product.query.filter_by(sku=sku).first() is not None:
        return jsonify({"error": "Product SKU already exists"}), 409

    product = Product(
        name=name,
        sku=sku,
        category_id=category_id,
        supplier_id=supplier_id,
        is_active=True,
    )

    db.session.add(product)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Product could not be saved"}), 409

    return jsonify({
        "message": "Product created successfully",
        "product": {
            "id": product.id,
            "name": product.name,
            "sku": product.sku,
            "category_id": product.category_id,
            "supplier_id": product.supplier_id,
            "quantity": product.quantity,
            "min_quantity": product.min_quantity,
            "unit": product.unit,
            "is_active": product.is_active,
        },
    }), 201

@products_bp.route("/products/<int:product_id>", methods=["PUT"])
@role_required("admin")
def update_product(product_id):
    product = db.session.get(Product, product_id)

    if product is None or not product.is_active:
        return jsonify({"error": "Product not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    name = data.get("name")
    sku = data.get("sku")
    category_id = data.get("category_id")
    supplier_id = data.get("supplier_id")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Product name is required"}), 400

    if not isinstance(sku, str) or not sku.strip():
        return jsonify({"error": "Product SKU is required"}), 400

    name = name.strip()
    sku = sku.strip()

    if len(name) > 150:
        return jsonify({"error": "Product name is too long"}), 400

    if len(sku) > 50:
        return jsonify({"error": "Product SKU is too long"}), 400

    if type(category_id) is not int or category_id <= 0:
        return jsonify({"error": "Invalid category ID"}), 400

    if type(supplier_id) is not int or supplier_id <= 0:
        return jsonify({"error": "Invalid supplier ID"}), 400

    if db.session.get(Category, category_id) is None:
        return jsonify({"error": "Category not found"}), 400

    if db.session.get(Supplier, supplier_id) is None:
        return jsonify({"error": "Supplier not found"}), 400

    existing_product = Product.query.filter(
        Product.sku == sku,
        Product.id != product_id,
    ).first()

    if existing_product is not None:
        return jsonify({"error": "Product SKU already exists"}), 409

    product.name = name
    product.sku = sku
    product.category_id = category_id
    product.supplier_id = supplier_id

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Product could not be updated"}), 409

    return jsonify({
        "message": "Product updated successfully",
        "product": {
            "id": product.id,
            "name": product.name,
            "sku": product.sku,
            "category_id": product.category_id,
            "supplier_id": product.supplier_id,
            "quantity": product.quantity,
            "min_quantity": product.min_quantity,
            "unit": product.unit,
            "is_active": product.is_active,
        },
    }), 200


@products_bp.route("/products/<int:product_id>", methods=["DELETE"])
@role_required("admin")
def delete_product(product_id):
    product = db.session.get(Product, product_id)

    if product is None or not product.is_active:
        return jsonify({"error": "Product not found"}), 404

    product.is_active = False
    db.session.commit()

    return jsonify({
        "message": "Product withdrawn successfully",
        "product": {
            "id": product.id,
            "name": product.name,
            "sku": product.sku,
            "is_active": product.is_active,
        },
    }), 200