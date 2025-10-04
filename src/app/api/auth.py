from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from src.app.core.config import settings
from src.app.core.security import create_access_token, hash_password, verify_password
from src.app.db.mongo import get_users_repo
from src.app.db.repositories import UsersRepository
from src.app.models.users import TokenResponse, UserCreate, UserOut

router = APIRouter()


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, users: UsersRepository = Depends(get_users_repo)):
    raise NotImplementedError("Реализуй эндпоинт регистрации.")


@router.post("/login", response_model=TokenResponse)
async def login(user: UserCreate, users: UsersRepository = Depends(get_users_repo)):
    raise NotImplementedError("Реализуй эндпоинт логина.")
