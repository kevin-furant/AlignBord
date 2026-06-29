from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from core.config import settings, ADMIN_PWD_HASH, pwd_context


def verify_password(plain: str) -> bool:
    """校验密码（与环境变量中的哈希比对）"""
    return pwd_context.verify(plain, ADMIN_PWD_HASH)


def create_token(username: str) -> str:
    """生成 JWT token"""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": username,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> str | None:
    """解码 token，返回 username 或 None"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None
