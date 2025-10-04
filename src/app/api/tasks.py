from __future__ import annotations

from datetime import date as date_cls
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.app.core.deps import get_current_user
from src.app.db.mongo import get_tasks_repo
from src.app.db.repositories import TaskDict, TasksRepository
from src.app.models.tasks import TaskCreate, TaskOut, TaskUpdate
from bson.errors import InvalidId

router = APIRouter()


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user),
):
    raise NotImplementedError("Реализуй эндпоинт создания задачи.")

@router.get("", response_model=list[TaskOut])
async def list_tasks(
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user),
    date: Optional[date_cls] = Query(default=None),
    type: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
):
    raise NotImplementedError("Реализуй эндпоинт получения списка задач.")


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: str, tasks: TasksRepository = Depends(get_tasks_repo), user=Depends(get_current_user)):
    raise NotImplementedError("Реализуй эндпоинт получения задачи по id.")



@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    patch: TaskUpdate,
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user),
):
    raise NotImplementedError("Реализуй эндпоинт обновления данных в задаче по id.")


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str, tasks: TasksRepository = Depends(get_tasks_repo), user=Depends(get_current_user)):
    raise NotImplementedError("Реализуй эндпоинт удаления задачи.")
