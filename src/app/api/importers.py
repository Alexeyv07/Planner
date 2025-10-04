from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.app.core.deps import get_current_user
from src.app.db.mongo import get_tasks_repo
from src.app.db.repositories import TaskDict, TasksRepository
from src.app.services.nager import fetch_nager_public_holidays, normalize_nager_item

router = APIRouter()


@router.post("/nager")
async def import_nager(
    country: Annotated[str, Query(min_length=2, max_length=2, description="ISO-2")],
    year: Annotated[int, Query(ge=1900, le=2100)],
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user),
):
    raise NotImplementedError("Реализуй эндпоинт интеграции NagerAPI (hint: Логика работы с API схожа с логикой из проекта 1).")
