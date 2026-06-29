from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db.database import get_db
from models.user import User
from core.security import verify_password, create_token, decode_token, hash_password

router = APIRouter()
bearer_scheme = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "user"


class UserResponse(BaseModel):
    id: int
    username: str
    role: str


def require_auth(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录，请先登录")
    user = decode_token(credentials.credentials)
    if user is None:
        raise HTTPException(status_code=401, detail="token 无效或已过期，请重新登录")
    return user


def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)):
    username = require_auth(credentials)
    db = next(get_db())
    try:
        user = db.query(User).filter(User.username == username).first()
        if not user or user.role != "admin":
            raise HTTPException(status_code=403, detail="仅管理员可执行此操作")
        return username
    finally:
        db.close()


@router.post("/api/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_token(body.username)
    return LoginResponse(access_token=token)


@router.post("/api/users", response_model=UserResponse)
def create_user(body: CreateUserRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    existing = db.query(User).filter(User.username == body.username).first()
    if existing:
        raise HTTPException(status_code=400, detail=f'用户 "{body.username}" 已存在')
    if len(body.password) < 4:
        raise HTTPException(status_code=400, detail="密码长度至少 4 位")

    user = User(username=body.username, hashed_password=hash_password(body.password), role=body.role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse(id=user.id, username=user.username, role=user.role)


@router.get("/api/users", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db), _=Depends(require_admin)):
    users = db.query(User).order_by(User.id).all()
    return [UserResponse(id=u.id, username=u.username, role=u.role) for u in users]


@router.get("/api/me")
def me(username: str = Depends(require_auth), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"username": user.username, "role": user.role}
