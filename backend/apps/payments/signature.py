import hashlib
import hmac


def sign(secret, body: bytes):
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify(secret, body: bytes, signature):
    """Fails closed when no secret is configured."""
    if not secret or not signature:
        return False
    return hmac.compare_digest(sign(secret, body).encode(), signature.encode())
