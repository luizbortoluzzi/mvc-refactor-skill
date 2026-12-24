import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from services.auth_service import AuthService

import models  # noqa: F401  (registra as tabelas no metadata antes do create_all)


def create_app(settings=None):
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    settings = settings or Settings()

    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['SETTINGS'] = settings

    CORS(app, origins=settings.cors_origins)
    db.init_app(app)
    app.extensions['auth_service'] = AuthService(settings.secret_key)

    for blueprint in (system_bp, task_bp, user_bp, report_bp, category_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == '__main__':
    config = app.config['SETTINGS']
    app.run(debug=config.debug, host=config.host, port=config.port)
