import os
import secrets
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional, Dict, List, Any  

import jwt
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Request, status
from passlib.context import CryptContext
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "fallback_dev_key_change_in_prod")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="КР3 — Задание 7.1 (RBAC)")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class Role(str, Enum):
    admin = "admin"
    user = "user"
    guest = "guest"

ROLE_PERMISSIONS: Dict[Role, List[str]] = {
    Role.admin:  ["create", "read", "update", "delete"],
    Role.user:   ["read", "update"],
    Role.guest:  ["read"],
}


fake_users_db: Dict[str, Any] = {}


class RegisterRequest(BaseModel):
    username: str
    password: str
    role: Role = Role.user  


class LoginRequest(BaseModel):
    username: str
    password: str


def find_user(username: str) -> Optional[str]:
    for stored in fake_users_db:
        if secrets.compare_digest(stored.encode(), username.encode()):
            return stored
    return None


def create_access_token(username: str, role: Role) -> str:
    payload = {
        "sub": username,
        "role": role.value,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(authorization: Optional[str]) -> Dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"username": payload["sub"], "role": Role(payload["role"])}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


def require_permission(permission: str, authorization: Optional[str]) -> Dict[str, Any]:
    user = get_current_user(authorization)
    if permission not in ROLE_PERMISSIONS[user["role"]]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user['role']}' has no '{permission}' permission",
        )
    return user


@app.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("1/minute")
def register(request: Request, body: RegisterRequest):
    if find_user(body.username):
        raise HTTPException(status_code=409, detail="User already exists")
    fake_users_db[body.username] = {
        "hashed_password": pwd_context.hash(body.password),
        "role": body.role,
    }
    return {"message": "New user created", "role": body.role}


@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, body: LoginRequest):
    stored = find_user(body.username)
    if stored is None:
        raise HTTPException(status_code=404, detail="User not found")
    if not pwd_context.verify(body.password, fake_users_db[stored]["hashed_password"]):
        raise HTTPException(status_code=401, detail="Authorization failed")
    role = fake_users_db[stored]["role"]
    token = create_access_token(stored, role)
    return {"access_token": token, "token_type": "bearer", "role": role}


@app.get("/protected_resource")
def protected_resource(authorization: str = Header(default=None)):
    """Доступно для admin и user (нужно право read)."""
    user = require_permission("read", authorization)
    return {"message": f"Welcome, {user['username']}!", "role": user["role"]}


@app.post("/admin/resource")
def admin_create(authorization: str = Header(default=None)):
    """Только admin — создание ресурса (create)."""
    user = require_permission("create", authorization)
    return {"message": "Resource created", "by": user["username"]}


@app.delete("/admin/resource/{resource_id}")
def admin_delete(resource_id: int, authorization: str = Header(default=None)):
    """Только admin — удаление ресурса (delete)."""
    user = require_permission("delete", authorization)
    return {"message": f"Resource {resource_id} deleted", "by": user["username"]}


@app.get("/user/resource/{resource_id}")
def user_read(resource_id: int, authorization: str = Header(default=None)):
    """admin и user — чтение (read)."""
    user = require_permission("read", authorization)
    return {"resource_id": resource_id, "data": "some data", "read_by": user["username"]}


@app.put("/user/resource/{resource_id}")
def user_update(resource_id: int, authorization: str = Header(default=None)):
    """admin и user — обновление (update)."""
    user = require_permission("update", authorization)
    return {"message": f"Resource {resource_id} updated", "by": user["username"]}


@app.get("/guest/resource")
def guest_read(authorization: str = Header(default=None)):
    """Любой авторизованный — только чтение (read)."""
    user = require_permission("read", authorization)
    return {"public_data": "Hello, guest!", "user": user["username"]}


@app.get("/roles/permissions")
def list_permissions():
    """Справочник ролей и разрешений (публичный)."""
    return {role.value: perms for role, perms in ROLE_PERMISSIONS.items()}