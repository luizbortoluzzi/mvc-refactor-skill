from datetime import datetime, timezone


def utcnow():
    """UTC sem tzinfo: mantém o formato já gravado no banco e devolvido pela API."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
