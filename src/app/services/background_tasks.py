import logging
from datetime import datetime, timedelta

from src.app.core.config import settings
from src.app.core.deps import _mongo_client
from src.app.db.repositories import MotorTasksRepository, MotorUsersRepository
from src.app.external.nager import NagerImporter
from src.app.external.weather_open_meteo import WeatherImporter
from src.app.external.news_spaceflight import NewsImporter
from src.app.services.import_service import execute_import
import httpx

logger = logging.getLogger("scheduler")


async def auto_import_task():
    """Автоматический импорт данных из внешних API."""
    try:
        if _mongo_client is None:
            logger.error("MongoDB client not initialized")
            return

        db = _mongo_client[settings.MONGO_DB]
        tasks_repo = MotorTasksRepository(db["tasks"])
        users_repo = MotorUsersRepository(db["users"])

        async with httpx.AsyncClient(
                timeout=settings.HTTP_TIMEOUT,
                limits=httpx.Limits(
                    max_connections=settings.HTTP_MAX_CONNECTIONS,
                    max_keepalive_connections=5
                ),
                headers={"Accept": "application/json"}
        ) as http_client:

            nager_importer = NagerImporter(http_client)
            weather_importer = WeatherImporter(http_client)
            news_importer = NewsImporter(http_client)

            users = await users_repo.list_all()

            imported_count = 0
            user_count = 0

            for user in users:
                user_count += 1

                try:
                    result = await execute_import(
                        importer=nager_importer,
                        user_id=user["id"],
                        tasks_repo=tasks_repo,
                        fetch_kwargs={"country": "RU", "year": datetime.now().year},
                        normalize_kwargs={"country": "RU"}
                    )
                    imported_count += result.imported
                except Exception as e:
                    logger.error(f"Nager import failed for user {user['id']}: {e}", exc_info=False)

                try:
                    result = await execute_import(
                        importer=weather_importer,
                        user_id=user["id"],
                        tasks_repo=tasks_repo,
                        fetch_kwargs={"lat": 55.7558, "lon": 37.6173, "days": 3},
                        normalize_kwargs={"lat": 55.7558, "lon": 37.6173, "hot_from": 25.0, "cold_to": 0.0}
                    )
                    imported_count += result.imported
                except Exception as e:
                    logger.error(f"Weather import failed for user {user['id']}: {e}", exc_info=False)

                try:
                    result = await execute_import(
                        importer=news_importer,
                        user_id=user["id"],
                        tasks_repo=tasks_repo,
                        fetch_kwargs={"q": "technology", "limit": 5},
                        normalize_kwargs={}
                    )
                    imported_count += result.imported
                except Exception as e:
                    logger.error(f"News import failed for user {user['id']}: {e}", exc_info=False)

            logger.info(f"Auto-import completed: imported {imported_count} tasks from {user_count} users")

    except Exception as e:
        logger.error(f"Auto-import failed: {e}", exc_info=True)


async def cleanup_expired_tasks():
    """Автоматическая очистка устаревших задач."""
    try:
        if _mongo_client is None:
            logger.error("MongoDB client not initialized")
            return

        db = _mongo_client[settings.MONGO_DB]
        tasks_repo = MotorTasksRepository(db["tasks"])

        cutoff_date = datetime.utcnow() - timedelta(days=settings.CLEANUP_EXPIRED_DAYS)
        cutoff_date_str = cutoff_date.strftime("%Y-%m-%d")

        deleted_completed = await tasks_repo.delete_many(
            status="completed",
            date_lt=cutoff_date_str
        )

        deleted_expired = await tasks_repo.delete_many(
            date_lt=cutoff_date_str
        )

        total_deleted = deleted_completed + deleted_expired
        logger.info(f"Cleanup completed: removed {total_deleted} expired tasks")

    except Exception as e:
        logger.error(f"Cleanup failed: {e}", exc_info=True)


async def check_reminders():
    """Проверка напоминаний о предстоящих событиях."""
    try:
        if _mongo_client is None:
            logger.error("MongoDB client not initialized")
            return

        db = _mongo_client[settings.MONGO_DB]
        tasks_repo = MotorTasksRepository(db["tasks"])

        now = datetime.utcnow()
        reminder_time = now + timedelta(minutes=settings.REMINDER_BEFORE_MINUTES)

        upcoming_tasks = await tasks_repo.find_upcoming(now, reminder_time)

        for task in upcoming_tasks:
            task_date = datetime.strptime(task["date"], "%Y-%m-%d")
            time_diff = task_date - now
            minutes_left = int(time_diff.total_seconds() / 60)

            logger.info(
                f"Reminder: '{task['title']}' in {minutes_left} minutes",
                extra={"user_id": task["user_id"], "task_id": task["id"]}
            )

        if upcoming_tasks:
            logger.info(f"Reminders checked: {len(upcoming_tasks)} tasks found")
        else:
            logger.debug("Reminders checked: no upcoming tasks found")

    except Exception as e:
        logger.error(f"Reminders check failed: {e}", exc_info=True)
