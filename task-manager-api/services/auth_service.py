"""Emissão de tokens de acesso assinados (HMAC) com o SECRET_KEY da aplicação."""
from itsdangerous import URLSafeTimedSerializer

TOKEN_SALT = 'auth-token'


class AuthService:
    def __init__(self, secret_key):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)

    def issue_token(self, user):
        return self._serializer.dumps({'user_id': user.id})
