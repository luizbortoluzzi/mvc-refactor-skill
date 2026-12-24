"""Composition root: monta configuração, banco, rotas e middlewares."""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from database import connection
from database.schema import init_db
from middlewares.error_handler import register_error_handlers
from routes import register_routes


def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        DEBUG=settings.debug,
        APP_ENV=settings.env,
        DATABASE_PATH=settings.database_path,
        ADMIN_TOKEN=settings.admin_token,
    )
    CORS(app, origins=settings.cors_origins)

    init_db(settings.database_path, seed=settings.seed_db)
    connection.init_app(app)
    register_routes(app)
    register_error_handlers(app)
    app.extensions["settings"] = settings
    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
app = create_app()


if __name__ == "__main__":
    cfg = app.extensions["settings"]
    logging.getLogger(__name__).info("Servidor iniciado em http://%s:%s", cfg.host, cfg.port)
    app.run(host=cfg.host, port=cfg.port, debug=cfg.debug)
