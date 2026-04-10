from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
import secrets
from typing import Dict

app = FastAPI(title="КР3 - Задание 6.2")
security = HTTPBasic()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
fake_users_db: Dict[str, dict] = {}

# Модели
class UserBase(BaseModel):
    username: str

class User(UserBase):
    password: str

class UserInDB(UserBase):
    hashed_password: str

def auth_user(credentials: HTTPBasicCredentials = Depends(security)):
    username_match = secrets.compare_digest(credentials.username, "testuser")
    if not username_match or credentials.username not in fake_users_db:
        raise HTTPException(401, "Invalid credentials", {"WWW-Authenticate": "Basic"})
    
    user = fake_users_db[credentials.username]
    if not pwd_context.verify(credentials.password, user["hashed_password"]):
        raise HTTPException(401, "Invalid credentials", {"WWW-Authenticate": "Basic"})
    return user

@app.post("/register", status_code=201)
def register(user: User):
    if user.username in fake_users_db:
        raise HTTPException(400, "User already exists")
    hashed_pw = pwd_context.hash(user.password)
    fake_users_db[user.username] = {"username": user.username, "hashed_password": hashed_pw}
    return {"message": "User added successfully"}

@app.get("/login")
def login(user: dict = Depends(auth_user)):
    return {"message": f"Welcome, {user['username']}!"}