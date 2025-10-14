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
    task_data = {
        "title": payload.title,
        "date": payload.date,
        "type": payload.type,
        "status": "todo",  # ДОБАВИЛ: статус по умолчанию
        "source": "local",  # ДОБАВИЛ: источник по умолчанию
        "meta": {}  # ДОБАВИЛ: пустые метаданные
    }

    created_task = await tasks.create(user["id"], task_data)
    return TaskOut(
        id=created_task["id"],
        title=created_task["title"],
        date=created_task["date"],
        type=created_task["type"],
        status=created_task["status"],
        source=created_task["source"]
    )

@router.get("", response_model=list[TaskOut])
async def list_tasks(
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user),
    date: Optional[date_cls] = Query(default=None),
    type: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
):
    task_list = await tasks.list(
        user_id=user["id"],
        date_eq=date,
        type_eq=type,
        q=q
    )

    return [
        TaskOut(
            id=task["id"],
            title=task["title"],
            date=task["date"],
            type=task["type"],
            status=task["status"],
            source=task["source"]
        )
        for task in task_list
    ]


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: str, tasks: TasksRepository = Depends(get_tasks_repo), user=Depends(get_current_user)):
    try:
        task = await tasks.get(user["id"], task_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return TaskOut(
        id=task["id"],
        title=task["title"],
        date=task["date"],
        type=task["type"],
        status=task["status"],
        source=task["source"]
    )



@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    patch: TaskUpdate,
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user),
):
    update_data = {}
    if patch.title is not None:
        update_data["title"] = patch.title
    if patch.date is not None:
        update_data["date"] = patch.date
    if patch.type is not None:
        update_data["type"] = patch.type
    if patch.status is not None:
        update_data["status"] = patch.status

    if not update_data:
        task = await tasks.get(user["id"], task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        return TaskOut(
            id=task["id"],
            title=task["title"],
            date=task["date"],
            type=task["type"],
            status=task["status"],
            source=task["source"]
        )
    try:
        updated_task = await tasks.update(user["id"], task_id, update_data)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return TaskOut(
        id=updated_task["id"],
        title=updated_task["title"],
        date=updated_task["date"],
        type=updated_task["type"],
        status=updated_task["status"],
        source=updated_task["source"]
    )


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str, tasks: TasksRepository = Depends(get_tasks_repo), user=Depends(get_current_user)):
    try:
        deleted = await tasks.delete(user["id"], task_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return None
