from passlib.context import CryptContext

# Argon2id is the docs-recommended algorithm (docs/07-security: "Password
# Hashing: Argon2id (preferred), bcrypt (acceptable)").
_pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _pwd_context.verify(password, password_hash)
