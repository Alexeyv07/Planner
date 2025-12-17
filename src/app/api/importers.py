from __future__ import annotations

from typing import Annotated

import httpx
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status, Request

from src.app.core.deps import get_current_user, get_nager_importer, get_weather_importer, get_news_importer
from src.app.core.deps import get_tasks_repo
from src.app.db.repositories import TasksRepository
from src.app.external.nager import NagerImporter
from src.app.external.weather_open_meteo import WeatherImporter
from src.app.external.news_spaceflight import NewsImporter
from src.app.models.tasks import ImportResult, NewsImportRequest, WeatherImportRequest
from src.app.services.import_service import execute_import
from src.app.cache.service import invalidate_user_cache
from src.app.cache.redis import RedisCache
from src.app.core.deps import get_cache_service

router = APIRouter()
logger = logging.getLogger("api")


@router.post("/nager", response_model=ImportResult)
async def import_nager(
        request: Request,
        country: Annotated[str, Query(min_length=2, max_length=2, description="ISO-2")],
        year: Annotated[int, Query(ge=1900, le=2100)],
        tasks: TasksRepository = Depends(get_tasks_repo),
        importer: NagerImporter = Depends(get_nager_importer),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user),
):
    try:
        result = await execute_import(
            importer=importer,
            user_id=user["id"],
            tasks_repo=tasks,
            fetch_kwargs={"country": country, "year": year},
            normalize_kwargs={"country": country}
        )

        await invalidate_user_cache(cache_service, user["id"], resource="tasks")

        logger.info(
            "Nager holidays imported, cache invalidated",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": 200,
                "user_id": user["id"]
            }
        )

        return result
    except httpx.HTTPStatusError as e:
        if 400 <= e.response.status_code < 500:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid request to external API"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="External API error"
            )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="External API timeout"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e)
        )


@router.post("/weather", response_model=ImportResult)
async def import_weather(
        request: Request,
        request_body: WeatherImportRequest,
        tasks: TasksRepository = Depends(get_tasks_repo),
        importer: WeatherImporter = Depends(get_weather_importer),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user),
):
    try:
        result = await execute_import(
            importer=importer,
            user_id=user["id"],
            tasks_repo=tasks,
            fetch_kwargs={
                "lat": request_body.lat,
                "lon": request_body.lon,
                "days": request_body.days
            },
            normalize_kwargs={
                "lat": request_body.lat,
                "lon": request_body.lon,
                "hot_from": request_body.hot_from,
                "cold_to": request_body.cold_to
            }
        )

        await invalidate_user_cache(cache_service, user["id"], resource="tasks")

        logger.info(
            "Weather imported, cache invalidated",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": 200,
                "user_id": user["id"]
            }
        )

        return result
    except httpx.HTTPStatusError as e:
        if 400 <= e.response.status_code < 500:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid request to external API"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="External API error"
            )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="External API timeout"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e)
        )


@router.post("/news", response_model=ImportResult)
async def import_news(
        request: Request,
        request_body: NewsImportRequest,
        tasks: TasksRepository = Depends(get_tasks_repo),
        importer: NewsImporter = Depends(get_news_importer),
        cache_service: RedisCache = Depends(get_cache_service),
        user=Depends(get_current_user),
):
    try:
        result = await execute_import(
            importer=importer,
            user_id=user["id"],
            tasks_repo=tasks,
            fetch_kwargs={
                "q": request_body.q,
                "from_date": request_body.from_,
                "limit": request_body.limit
            },
            normalize_kwargs={}
        )

        await invalidate_user_cache(cache_service, user["id"], resource="tasks")

        logger.info(
            "News imported, cache invalidated",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": 200,
                "user_id": user["id"]
            }
        )

        return result
    except httpx.HTTPStatusError as e:
        if 400 <= e.response.status_code < 500:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid request to external API"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="External API error"
            )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="External API timeout"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e)
        )
