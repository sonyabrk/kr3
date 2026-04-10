import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict  # ← Добавлен Dict для совместимости с Python 3.9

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
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="КР3 — Задание 6.5")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

fake_users_db: Dict[str, str] = {}


class UserCredentials(BaseModel):
    username: str
    password: str


def find_user(username: str) -> Optional[str]:
    """Ищет пользователя через secrets.compare_digest для защиты от тайм-атак."""
    for stored in fake_users_db:
        if secrets.compare_digest(stored.encode(), username.encode()):
            return stored
    return None


def create_access_token(username: str) -> str:
    payload = {
        "sub": username,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


# --- Эндпоинты ---
@app.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("1/minute")
def register(request: Request, body: UserCredentials):
    if find_user(body.username) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")
    fake_users_db[body.username] = pwd_context.hash(body.password)
    return {"message": "New user created"}


@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, body: UserCredentials):
    stored_username = find_user(body.username)
    if stored_username is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not pwd_context.verify(body.password, fake_users_db[stored_username]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authorization failed")
    token = create_access_token(stored_username)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/protected_resource")
def protected_resource(authorization: str = Header(default=None)):
    payload = verify_token(authorization)
    return {"message": "Access granted", "user": payload.get("sub")}