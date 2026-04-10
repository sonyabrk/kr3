import secrets
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from passlib.context import CryptContext
from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

MODE = os.getenv("MODE", "DEV").upper()
DOCS_USER = os.getenv("DOCS_USER", "admin")
DOCS_PASSWORD = os.getenv("DOCS_PASSWORD", "secret")

if MODE not in ("DEV", "PROD"):
    raise ValueError(f"Недопустимое значение MODE='{MODE}'. Допустимые значения: DEV, PROD")

# В PROD режиме полностью отключаем стандартную документацию
app = FastAPI(
    title="КР3 — Задание 6.3",
    docs_url=None,
    redoc_url=None,
    openapi_url=None if MODE == "PROD" else "/openapi.json",
)

security = HTTPBasic()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- In-memory база пользователей ---
fake_users_db: dict = {}


# --- Модели ---
class UserBase(BaseModel):
    username: str

class User(UserBase):
    password: str

class UserInDB(UserBase):
    hashed_password: str


# --- Аутентификация пользователя (DRY — переиспользуем из 6.2) ---
def auth_user(credentials: HTTPBasicCredentials = Depends(security)) -> UserInDB:
    username = credentials.username
    password = credentials.password

    # Ищем пользователя через secrets.compare_digest
    found_user = None
    for stored_username, user in fake_users_db.items():
        if secrets.compare_digest(stored_username.encode(), username.encode()):
            found_user = user
            break

    if found_user is None or not pwd_context.verify(password, found_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return found_user


# --- DEV: защита /docs через Basic Auth ---
if MODE == "DEV":
    def verify_docs_credentials(credentials: HTTPBasicCredentials = Depends(security)):
        correct_user = secrets.compare_digest(credentials.username.encode(), DOCS_USER.encode())
        correct_pass = secrets.compare_digest(credentials.password.encode(), DOCS_PASSWORD.encode())
        if not (correct_user and correct_pass):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
                headers={"WWW-Authenticate": "Basic"},
            )

    @app.get("/docs", include_in_schema=False)
    async def custom_swagger_ui(credentials: HTTPBasicCredentials = Depends(security)):
        verify_docs_credentials(credentials)
        return get_swagger_ui_html(openapi_url="/openapi.json", title="API Docs")

    @app.get("/openapi.json", include_in_schema=False)
    async def custom_openapi(credentials: HTTPBasicCredentials = Depends(security)):
        verify_docs_credentials(credentials)
        return get_openapi(title=app.title, version="1.0.0", routes=app.routes)

elif MODE == "PROD":
    @app.get("/docs", include_in_schema=False)
    async def docs_disabled():
        raise HTTPException(status_code=404, detail="Not Found")

    @app.get("/openapi.json", include_in_schema=False)
    async def openapi_disabled():
        raise HTTPException(status_code=404, detail="Not Found")

    @app.get("/redoc", include_in_schema=False)
    async def redoc_disabled():
        raise HTTPException(status_code=404, detail="Not Found")


# --- Эндпоинты (из 6.2) ---
@app.post("/register")
def register(user: User):
    if user.username in fake_users_db:
        raise HTTPException(status_code=409, detail="User already exists")
    hashed = pwd_context.hash(user.password)
    fake_users_db[user.username] = UserInDB(username=user.username, hashed_password=hashed)
    return {"message": f"User '{user.username}' registered successfully"}


@app.get("/login")
def login(current_user: UserInDB = Depends(auth_user)):
    return {"message": f"Welcome, {current_user.username}!"}