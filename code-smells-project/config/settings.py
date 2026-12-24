"""Configuração lida do ambiente. Único módulo que acessa os.environ."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)

API_VERSION = "1.0.0"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRODUCTION_ENVS = ("production", "producao")


def _bool(value, default):
    if value is None or value == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "on", "sim")


class Settings:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.env = env.get("APP_ENV", "development")
        self.is_production = self.env.lower() in PRODUCTION_ENVS
        self.host = env.get("HOST", "127.0.0.1")
        self.port = int(env.get("PORT", "5000"))
        self.debug = _bool(env.get("DEBUG"), False)
        self.database_path = env.get("DATABASE_PATH") or os.path.join(PROJECT_ROOT, "loja.db")
        origens = env.get("CORS_ORIGINS", "*").strip()
        # padrão "*" mantém o comportamento original; restrinja em produção
        self.cors_origins = "*" if origens == "*" else [o.strip() for o in origens.split(",") if o.strip()]
        self.seed_db = _bool(env.get("SEED_DB"), not self.is_production)
        self.admin_token = env.get("ADMIN_TOKEN", "")
        self.secret_key = env.get("SECRET_KEY") or self._dev_secret()
        if not self.admin_token:
            logger.warning("ADMIN_TOKEN ausente: rotas /admin/* ficarão bloqueadas")

    def _dev_secret(self):
        if self.is_production:
            raise RuntimeError("SECRET_KEY é obrigatória em produção")
        logger.warning("SECRET_KEY ausente: usando chave aleatória de desenvolvimento")
        return secrets.token_hex(32)
