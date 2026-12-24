"""Configuração da aplicação: único ponto que lê variáveis de ambiente."""
import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TRUE_VALUES = ('1', 'true', 'yes', 'on')


class Settings:
    def __init__(self, env=None):
        if env is None:
            load_dotenv(PROJECT_ROOT / '.env')
            env = os.environ

        self.app_env = env.get('APP_ENV', 'development')
        self.debug = env.get('FLASK_DEBUG', 'false').strip().lower() in TRUE_VALUES
        self.host = env.get('HOST', '127.0.0.1')
        self.port = int(env.get('PORT', '5000'))
        self.database_url = env.get('DATABASE_URL', 'sqlite:///tasks.db')
        self.cors_origins = self._parse_origins(env.get('CORS_ORIGINS', '*'))
        self.secret_key = env.get('SECRET_KEY') or self._dev_secret()

    @property
    def is_production(self):
        return self.app_env == 'production'

    def _dev_secret(self):
        if self.is_production:
            raise RuntimeError('SECRET_KEY é obrigatória em produção')
        logger.warning('SECRET_KEY ausente: usando chave aleatória de desenvolvimento '
                       '(tokens emitidos deixam de valer a cada reinício)')
        return secrets.token_hex(32)

    @staticmethod
    def _parse_origins(raw):
        raw = raw.strip()
        if raw == '*':
            return '*'
        return [origin.strip() for origin in raw.split(',') if origin.strip()]
