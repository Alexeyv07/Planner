import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.app.core.config import settings
from src.app.core.deps import (
    get_tasks_repo, get_users_repo,
    get_nager_importer, get_weather_importer, get_news_importer
)
from src.app.services.background_tasks import (
    auto_import_task,
    cleanup_expired_tasks,
    check_reminders
)

logger = logging.getLogger("scheduler")


class TaskScheduler:
    """Планировщик фоновых задач."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    async def _get_dependencies_for_auto_import(self):
        """Получает зависимости для auto_import_task."""
        tasks_repo = await get_tasks_repo()
        users_repo = await get_users_repo()
        nager_importer = await get_nager_importer()
        weather_importer = await get_weather_importer()
        news_importer = await get_news_importer()

        return tasks_repo, users_repo, nager_importer, weather_importer, news_importer

    async def _get_dependencies_for_cleanup(self):
        """Получает зависимости для cleanup_expired_tasks."""
        tasks_repo = await get_tasks_repo()
        return tasks_repo

    async def _get_dependencies_for_reminders(self):
        """Получает зависимости для check_reminders."""
        tasks_repo = await get_tasks_repo()
        return tasks_repo

    def setup_tasks(self):
        """Настройка задач в планировщике."""
        # Автоматический импорт
        if settings.AUTO_IMPORT_ENABLED:
            self.scheduler.add_job(
                self._run_auto_import,
                IntervalTrigger(minutes=settings.AUTO_IMPORT_INTERVAL_MINUTES),
                id="auto_import",
                name="Автоматический импорт данных",
                replace_existing=True
            )
            logger.info("Auto-import task scheduled")

        # Автоматическая очистка
        if settings.CLEANUP_ENABLED:
            self.scheduler.add_job(
                self._run_cleanup,
                IntervalTrigger(hours=settings.CLEANUP_INTERVAL_HOURS),
                id="cleanup",
                name="Автоматическая очистка устаревших задач",
                replace_existing=True
            )
            logger.info("Cleanup task scheduled")

        # Напоминания
        if settings.REMINDERS_ENABLED:
            self.scheduler.add_job(
                self._run_reminders,
                IntervalTrigger(minutes=settings.REMINDER_CHECK_INTERVAL_MINUTES),
                id="reminders",
                name="Проверка напоминаний",
                replace_existing=True
            )
            logger.info("Reminders task scheduled")

    async def _run_auto_import(self):
        """Обертка для auto_import_task с получением зависимостей."""
        tasks_repo, users_repo, nager_importer, weather_importer, news_importer = \
            await self._get_dependencies_for_auto_import()

        await auto_import_task(
            tasks_repo=tasks_repo,
            users_repo=users_repo,
            nager_importer=nager_importer,
            weather_importer=weather_importer,
            news_importer=news_importer
        )

    async def _run_cleanup(self):
        """Обертка для cleanup_expired_tasks с получением зависимостей."""
        tasks_repo = await self._get_dependencies_for_cleanup()
        await cleanup_expired_tasks(tasks_repo=tasks_repo)

    async def _run_reminders(self):
        """Обертка для check_reminders с получением зависимостей."""
        tasks_repo = await self._get_dependencies_for_reminders()
        await check_reminders(tasks_repo=tasks_repo)

    def start(self):
        """Запуск планировщика."""
        if settings.SCHEDULER_ENABLED:
            self.setup_tasks()
            self.scheduler.start()
            logger.info("Scheduler started")

    def shutdown(self):
        """Остановка планировщика."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")


# Глобальный экземпляр
scheduler = TaskScheduler()