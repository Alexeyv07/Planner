from __future__ import annotations

from typing import Any, Protocol


class ExternalImporter(Protocol):
    """
    Протокол для всех внешних импортеров.
    """

    async def fetch_raw(self, **kwargs: Any) -> dict | list:
        """
        Выполняет HTTP-запрос к внешнему API и возвращает сырые данные.

        Raises:
            httpx.HTTPStatusError: при ошибках HTTP
            httpx.TimeoutException: при таймауте
        """
        pass

    def normalize(self, raw: dict | list, **kwargs: Any) -> list[dict[str, Any]]:
        """
        Нормализует сырые данные API к формату TaskDict.

        Returns:
            Список словарей с полями: title, date, type, status, source, meta
        """
        pass
