from __future__ import annotations

from datetime import date as date_cls
from typing import Optional
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from fastapi.responses import JSONResponse

from src.app.core.deps import get_current_user, get_tasks_repo, get_cache_service
from src.app.db.repositories import TaskDict, TasksRepository
from src.app.models.tasks import TaskCreate, TaskOut, TaskUpdate
from src.app.cache.service import get_cached_response, set_cached_response, invalidate_user_cache
from src.app.cache.keys import make_cache_key
from src.app.core.config import settings
from src.app.cache.redis import RedisCache

from bson.errors import InvalidId

router = APIRouter()
logger = logging.getLogger("api")


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
        request: Request,
        payload: TaskCreate,
        tasks: TasksRepository = Depends(get_tasks_repo),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user),
):
    task_data = {
        "title": payload.title,
        "date": payload.date.isoformat(),
        "type": payload.type,
        "status": "todo",
        "source": "local",
        "meta": {}
    }

    created_task = await tasks.create(user["id"], task_data)

    await invalidate_user_cache(cache_service, user["id"], resource="tasks")

    logger.info(
        "Task created, cache invalidated",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status": 201,
            "user_id": user["id"]
        }
    )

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
        request: Request,
        tasks: TasksRepository = Depends(get_tasks_repo),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user),
        date: Optional[date_cls] = Query(default=None),
        type: Optional[str] = Query(default=None),
        q: Optional[str] = Query(default=None),
):
    force_refresh = request.headers.get("Cache-Control") == "no-cache"

    query_params = {}
    if date: query_params["date"] = date.isoformat()
    if type: query_params["type"] = type
    if q: query_params["q"] = q

    cached, is_hit = await get_cached_response(
        cache_service=cache_service,
        user_id=user["id"],
        method="GET",
        path="/tasks",
        query_params=query_params,
        ttl=settings.CACHE_TTL_TASKS,
        force_refresh=force_refresh
    )

    if is_hit:
        response = JSONResponse(content=cached)
        response.headers["X-Cache"] = "HIT"
        return response

    user_tasks = await tasks.list(user["id"], date_eq=date, type_eq=type, q=q)
    if not user_tasks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No tasks found",
        )

    task_list = [
        TaskOut(
            id=task["id"],
            title=task["title"],
            date=task["date"],
            type=task["type"],
            status=task["status"],
            source=task["source"]
        )
        for task in user_tasks
    ]

    await set_cached_response(
        cache_service=cache_service,
        user_id=user["id"],
        method="GET",
        path="/tasks",
        query_params=query_params,
        value=[task.dict() for task in task_list],
        ttl=settings.CACHE_TTL_TASKS,
        resource="tasks"
    )

    response = JSONResponse(content=[task.dict() for task in task_list])
    response.headers["X-Cache"] = "MISS"
    return response


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: str,
    tasks: TasksRepository = Depends(get_tasks_repo),
    user=Depends(get_current_user)
):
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
        request: Request,
        task_id: str,
        patch: TaskUpdate,
        tasks: TasksRepository = Depends(get_tasks_repo),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user),
):
    update_data = {}
    if patch.title is not None:
        update_data["title"] = patch.title
    if patch.date is not None:
        update_data["date"] = patch.date.isoformat()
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

    await invalidate_user_cache(cache_service, user["id"], resource="tasks")

    logger.info(
        "Task updated, cache invalidated",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status": 200,
            "user_id": user["id"]
        }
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
async def delete_task(
        request: Request,
        task_id: str,
        tasks: TasksRepository = Depends(get_tasks_repo),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user)
):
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

    await invalidate_user_cache(cache_service, user["id"], resource="tasks")

    logger.info(
        "Task deleted, cache invalidated",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status": 204,
            "user_id": user["id"]
        }
    )

    return None
