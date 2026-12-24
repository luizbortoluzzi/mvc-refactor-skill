"""Registro de todas as rotas da API."""
from routes.pedido_routes import bp as pedido_bp
from routes.produto_routes import bp as produto_bp
from routes.relatorio_routes import bp as relatorio_bp
from routes.sistema_routes import bp as sistema_bp
from routes.usuario_routes import bp as usuario_bp

BLUEPRINTS = (produto_bp, usuario_bp, pedido_bp, relatorio_bp, sistema_bp)


def register_routes(app):
    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)
