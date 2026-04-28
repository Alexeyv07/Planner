from __future__ import annotations

from datetime import date
from typing import Any, Optional
import hashlib

import httpx

from src.app.external.base import ExternalImporter

SPACEFLIGHT_URL = "https://api.spaceflightnewsapi.net/v4/articles"


class NewsImporter(ExternalImporter):
    """Импортер новостей из Spaceflight News API."""

    def __init__(self, http_client: httpx.AsyncClient):
        self.client = http_client

    async def fetch_raw(self, **kwargs: Any) -> dict:
        """
        Получает новости по запросу.
        """
        q = kwargs["q"]
        from_date = kwargs.get("from_date")
        limit = kwargs.get("limit", 20)
        params = {
            "search": q,
            "limit": limit
        }
        if from_date:
            params["published_at_gte"] = from_date.isoformat()

        response = await self.client.get(SPACEFLIGHT_URL, params=params)
        response.raise_for_status()
        return response.json()

    def normalize(self, raw: dict, **kwargs: Any) -> list[dict[str, Any]]:
        """
        Нормализует новости к формату TaskDict.
        """
        tasks = []
        for article in raw.get("results", []):
            article_id = article.get("id")
            url = article.get("url", "")
            title = article.get("title", "Untitled")
            published_at = article.get("published_at", "")

            if article_id:
                source_id = f"spaceflight_{article_id}"
            else:
                url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
                source_id = f"spaceflight_{url_hash}"

            tasks.append({
                "title": title,
                "date": published_at[:10],
                "type": "news",
                "status": "todo",
                "source": "spaceflight",
                "meta": {
                    "source_id": source_id,
                    "source_url": url,
                    "type": "news"
                },
            })

        return tasks
