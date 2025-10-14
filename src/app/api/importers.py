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
    try:
        holidays_data = await fetch_nager_public_holidays(year, country)

        if not holidays_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to bad request"
            )

        normalized_items = []
        for item in holidays_data:
            normalized = normalize_nager_item(item, country)
            normalized_items.append(normalized)

        imported_count, imported_tasks = await tasks.insert_many_nager(
            user["id"], normalized_items
        )

        return {
            "imported": imported_count,
            "skipped": len(normalized_items) - imported_count,
            "details": [
                {
                    "id": task["id"],
                    "title": task["title"],
                    "date": task["date"],
                    "type": task["type"]
                }
                for task in imported_tasks
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"External API error: {str(e)}"
        )