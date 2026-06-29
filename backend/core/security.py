"""认证与用户管理——使用 bcrypt 直接处理密码，不依赖 passlib"""

from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from core.config import settings

JWT_SECRET = getattr(settings, "JWT_SECRET", "dev-secret-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(getattr(settings, "JWT_EXPIRE_MINUTES", "480"))
ADMIN_USERNAME = getattr(settings, "ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = getattr(settings, "ADMIN_PASSWORD", "admin123")


def _trunc(pw: str) -> bytes:
    return pw.encode("utf-8")[:72]


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(_trunc(plain), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(_trunc(plain), hashed.encode())


def create_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {"sub": username, "exp": expire, "iat": datetime.now(timezone.utc)}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


def init_admin_user(db: Session):
    from models.user import User
    existing = db.query(User).filter(User.username == ADMIN_USERNAME).first()
    if existing:
        return
    admin = User(
        username=ADMIN_USERNAME,
        hashed_password=hash_password(ADMIN_PASSWORD),
        role="admin",
    )
    db.add(admin)
    db.commit()
    print(f'[auth] 默认账号 "{ADMIN_USERNAME}" 已创建')
