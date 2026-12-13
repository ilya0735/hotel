from datetime import timedelta, datetime, UTC

import jwt
from pwdlib import PasswordHash

from app.core import config



password_hash = PasswordHash.recommended()

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)



def create_access_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(UTC) + config.ACCESS_TOKEN_LIFETIME
    }

    return jwt.encode(
        payload,
        config.JWT_SECRET_KEY,
        algorithm=config.JWT_ALGORITHM
    )


def get_token_user_id(token: str) -> int | None:
    try:
        payload = jwt.decode(
            token,
            config.JWT_SECRET_KEY,
            algorithms=[config.JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )

        return int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None