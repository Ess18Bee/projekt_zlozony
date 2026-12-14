from flask import Flask
from flask_login import LoginManager
from app.config import Config
from app.models import db, User
from app.routes.health import health_bp
from app.services.migrations import migrate_database

login_manager = LoginManager()


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.movements import movements_bp
    from app.routes.products import products_bp
    from app.routes.web import web_bp

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()
        migrate_database()

    # Rejestracja blueprintów
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(movements_bp, url_prefix="/api")
    app.register_blueprint(products_bp, url_prefix="/api")
    app.register_blueprint(web_bp)

    return app