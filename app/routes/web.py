
from flask import Blueprint, abort, redirect, render_template, url_for
from flask_login import current_user
from app.models import Category, Supplier
from app.services.product_service import get_all_products

web_bp = Blueprint("web", __name__)


@web_bp.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("web.products"))
    return redirect(url_for("web.login"))


@web_bp.route("/login", methods=["GET"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("web.products"))
    return render_template("login.html")


@web_bp.route("/products", methods=["GET"])
def products():
    if not current_user.is_authenticated:
        return redirect(url_for("web.login"))
    items = get_all_products()
    return render_template("products.html", products=items)


@web_bp.route("/products/new", methods=["GET"])
def product_new():
    if not current_user.is_authenticated:
        return redirect(url_for("web.login"))

    if current_user.role != "admin":
        abort(403)

    categories = Category.query.order_by(Category.name).all()
    suppliers = Supplier.query.order_by(Supplier.name).all()

    return render_template(
        "product_form.html",
        categories=categories,
        suppliers=suppliers
    )
