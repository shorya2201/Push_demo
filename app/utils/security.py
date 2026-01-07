from datetime import datetime, timedelta
import redis
from jose import jwt
import bcrypt  # <--- NEW IMPORT
from app.config import settings

# REMOVED: pwd_context = CryptContext(...)

redis_client = redis.Redis(
    host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0, decode_responses=True
)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Docstring for verify_password

    :param plain_password: Description
    :type plain_password: str
    :param hashed_password: Description
    :type hashed_password: str
    :return: Description
    :rtype: bool
    """
    # 1. Bcrypt truncates at 72 bytes, so we keep your truncation logic
    plain_password_bytes = plain_password.encode("utf-8")[:72]

    # 2. Ensure the hashed password from DB is in bytes
    hashed_password_bytes = hashed_password.encode("utf-8")

    # 3. Check using the direct bcrypt library
    return bcrypt.checkpw(plain_password_bytes, hashed_password_bytes)


def get_password_hash(password: str) -> str:
    """
    Docstring for get_password_hash

    :param password: Description
    :type password: str
    :return: Description
    :rtype: str
    """
    # 1. Encode and truncate to 72 bytes
    password_bytes = password.encode("utf-8")[:72]

    # 2. Generate salt and hash
    # gensalt() generates a random salt
    hashed_bytes = bcrypt.hashpw(password_bytes, bcrypt.gensalt())

    # 3. Return as string for storage in your database
    return hashed_bytes.decode("utf-8")


def create_access_token(data: dict):
    """
    Docstring for create_access_token

    :param data: Description
    :type data: dict
    """
    to_encode = data.copy()
    expire = datetime.now() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict):
    """
    Docstring for create_refresh_token

    :param data: Description
    :type data: dict
    """
    to_encode = data.copy()
    expire = datetime.now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def add_token_to_blacklist(token: str):
    """
    Docstring for add_token_to_blacklist

    :param token: Description
    :type token: str
    """
    redis_client.setex(
        f"blacklist:{token}", settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, "true"
    )


def is_token_blacklisted(token: str):
    """
    Docstring for is_token_blacklisted

    :param token: Description
    :type token: str
    """
    return redis_client.exists(f"blacklist:{token}") > 0


# --- ADD THIS MISSING FUNCTION AT THE BOTTOM ---
def verify_token(token: str):
    """
    Decodes a JWT token and returns the payload (dict) if valid.
    Returns None if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None
