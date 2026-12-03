
from flask import Blueprint, render_template

web_bp = Blueprint("web", __name__)

# Przykladowe produkty sklepu spozywczego
DEMO_PRODUCTS = [
    {
        "code": "P001",
        "name": "Mleko 2% 1 l",
        "category": "Nabiał",
        "price": 3.99,
        "quantity": 24,
        "unit": "szt.",
    },
    {
        "code": "P002",
        "name": "Chleb pszenny",
        "category": "Pieczywo",
        "price": 4.50,
        "quantity": 12,
        "unit": "szt.",
    },
    {
        "code": "P003",
        "name": "Masło 200 g",
        "category": "Nabiał",
        "price": 7.99,
        "quantity": 5,
        "unit": "szt.",
    },
    {
        "code": "P004",
        "name": "Filet z kurczaka",
        "category": "Mięso",
        "price": 22.99,
        "quantity": 15,
        "unit": "kg",
    },
    {
        "code": "P005",
        "name": "Ziemniaki",
        "category": "Warzywa",
        "price": 2.49,
        "quantity": 40,
        "unit": "kg",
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
