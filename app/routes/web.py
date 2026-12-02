from flask import Blueprint, render_template

web_bp = Blueprint("web", __name__)

DEMO_PRODUCTS = [
    {
        "code": "P001",
        "name": "Mleko 2% 1L",
        "category": "Nabiał",
        "quantity": 24,
    },
    {
        "code": "P002",
        "name": "Chleb pszenny",
        "category": "Pieczywo",
        "quantity": 12,
    },
    {
        "code": "P003",
        "name": "Masło 200g",
        "category": "Nabiał",
        "quantity": 5,
    },
]


@web_bp.route("/")
def home():
    return render_template("login.html")


@web_bp.route("/login")
def login():
    return render_template("login.html")


@web_bp.route("/products-demo")
def products_demo():
    return render_template(
        "products.html",
        products=DEMO_PRODUCTS,
    )
