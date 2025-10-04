from __future__ import annotations

from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.app.core.security import decode_token
from src.app.db.mongo import get_users_repo
from src.app.db.repositories import UsersRepository

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    users: Annotated[UsersRepository, Depends(get_users_repo)],
):
    raise NotImplementedError("Реализуй логику получения текущего пользователя и проверки JWT токена.")
