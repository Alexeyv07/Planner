from __future__ import annotations

import re
import logging
from typing import Any, List, Dict

import httpx

from src.app.external.base import ExternalImporter

NAGER_BASE_URL = "https://date.nager.at/api/v3/PublicHolidays"

_slug_non_alnum = re.compile(r"[^a-z0-9]+")
_slug_multi_underscore = re.compile(r"_+")


def slugify(text: str, *, max_len: int = 40) -> str:
    t = text.lower()
    t = _slug_non_alnum.sub("_", t)
    t = _slug_multi_underscore.sub("_", t).strip("_")
    if len(t) > max_len:
        t = t[:max_len].rstrip("_")
    return t or "item"


class NagerImporter(ExternalImporter):
    """Импортер праздников из Nager.Date API."""

    def __init__(self, http_client: httpx.AsyncClient):
        self.client = http_client

    async def fetch_raw(self, **kwargs: Any) -> list[dict]:
        """
        Получает список праздников для страны и года.
        """
        country = kwargs["country"]
        year = kwargs["year"]
        if not (0 <= year <= 2100):
            raise ValueError("Year must be between 0 and 2100")
        if not re.match(r'^[A-Z]{2}$', country):
            raise ValueError("Country must be a 2-letter ISO code")

        url = f"{NAGER_BASE_URL}/{year}/{country}"

        try:
<<<<<<< .merge_file_vVNZHb
            async with create_http_client() as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return []
            raise
        except httpx.TimeoutException:
            raise

=======
            response = await self.client.get(url)

            if response.status_code == 200:
                data = response.json()
                return data
            elif response.status_code == 404:
                return []
            else:
                logger = logging.getLogger(__name__)
                logger.warning(f"Nager API returned status {response.status_code} for {url}")
                return []

        except httpx.TimeoutException:
            logger = logging.getLogger(__name__)
            logger.error(f"Nager API timeout for {url}")
            raise
        except httpx.HTTPStatusError as e:
            logger = logging.getLogger(__name__)
            logger.error(f"Nager API HTTP error: {e}")
            raise
        except Exception as e:
            logger = logging.getLogger(__name__)
            logger.error(f"Nager API unexpected error: {e}")
            raise
>>>>>>> .merge_file_moiep4

    def normalize(self, raw: list[dict], **kwargs: Any) -> list[dict[str, Any]]:
        """
        Нормализует праздники к формату TaskDict.
        """
        country = kwargs["country"]
        normalized_items = []
        for item in raw:
            title = str(item.get("localName") or item.get("name") or "").strip() or "Holiday"
            date_iso = str(item.get("date") or "")[:10]
            slug = slugify(title)
            source_id = f"nager_{country}_{date_iso}_{slug}"
            normalized_items.append({
                "title": title,
                "date": date_iso,
                "type": "holiday",
                "status": "todo",
                "source": "nager",
                "meta": {
                    "source_id": source_id,
                    "type": "holiday"
                },
            })
        return normalized_items


async def fetch_nager_public_holidays(year: int, country: str) -> List[Dict]:
    import httpx
    async with httpx.AsyncClient(timeout=10.0) as client:
        importer = NagerImporter(client)
        return await importer.fetch_raw(country=country, year=year)
