from __future__ import annotations

from typing import Any

import httpx

from src.app.core.http import create_http_client
from src.app.external.base import ExternalImporter

OPENMETEO_URL = "https://api.open-meteo.com/v1/forecast"
RAIN_CODES = {51, 52, 53, 54, 55, 56, 57, 61, 62, 63, 64, 65, 66, 67, 80, 81, 82}


class WeatherImporter(ExternalImporter):
    """Импортер погодных задач из Open-Meteo API."""

    async def fetch_raw(self, **kwargs: Any) -> dict:
        """
        Получает прогноз погоды на указанное количество дней.
        """
        lat = kwargs["lat"]
        lon = kwargs["lon"]
        days = kwargs.get("days", 3)
        params = {
            "latitude": lat,
            "longitude": lon,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min",
            "forecast_days": days,
            "timezone": "auto"
        }

        async with create_http_client() as client:
            response = await client.get(OPENMETEO_URL, params=params)
            response.raise_for_status()
            return response.json()

    def normalize(self, raw: dict, **kwargs: Any) -> list[dict[str, Any]]:
        """
        Генерирует задачи по погодным условиям.

        Для каждого дня проверяет:
        - weathercode в RAIN_CODES → "Взять зонт"
        - temperature_2m_max >= hot_from → "Пить больше воды"
        - temperature_2m_min <= cold_to → "Тёплая одежда"
        """
        lat = kwargs["lat"]
        lon = kwargs["lon"]
        hot_from = kwargs.get("hot_from", 25.0)
        cold_to = kwargs.get("cold_to", 0.0)
        tasks = []
        daily = raw.get("daily", {})
        dates = daily.get("time", [])
        codes = daily.get("weathercode", [])
        temps_max = daily.get("temperature_2m_max", [])
        temps_min = daily.get("temperature_2m_min", [])

        for i, date_str in enumerate(dates):
            # Проверка осадков
            if i < len(codes) and codes[i] in RAIN_CODES:
                source_id = f"openmeteo_{lat}_{lon}_{date_str}_rain"
                tasks.append({
                    "title": "Взять зонт",
                    "date": date_str,
                    "type": "task",
                    "status": "todo",
                    "source": "open-meteo",
                    "meta": {
                        "source_id": source_id, # type не должен находиться в meta!!!
                        "type": "task"
                    }
                })

            # Проверка жары
            if i < len(temps_max) and temps_max[i] >= hot_from:
                source_id = f"openmeteo_{lat}_{lon}_{date_str}_hot"
                tasks.append({
                    "title": "Пить больше воды",
                    "date": date_str,
                    "type": "task",
                    "status": "todo",
                    "source": "open-meteo",
                    "meta": {
                        "source_id": source_id, # type не должен находиться в meta!!!
                        "type": "task"
                    }
                })

            # Проверка холода
            if i < len(temps_min) and temps_min[i] <= cold_to:
                source_id = f"openmeteo_{lat}_{lon}_{date_str}_cold"
                tasks.append({
                    "title": "Тёплая одежда",
                    "date": date_str,
                    "type": "task",
                    "status": "todo",
                    "source": "open-meteo",
                    "meta": {
                        "source_id": source_id, # type не должен находиться в meta!!!
                        "type": "task"
                    }
                })

        return tasks