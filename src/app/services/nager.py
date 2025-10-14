from __future__ import annotations

import re
import httpx
from typing import Any, Dict, List

NAGER_BASE_URL = "https://date.nager.at/api/v3/PublicHolidays"


async def fetch_nager_public_holidays(year: int, country: str) -> List[Dict[str, Any]]:
    if not (0 <= year <= 2100):
        raise ValueError("Year must be between 0 and 2100")
    if not re.match(r'^[A-Z]{2}$', country):
        raise ValueError("Country must be a 2-letter ISO code")

    url = f"{NAGER_BASE_URL}/{year}/{country}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=30)

            if response.status_code == 200:
                data = response.json()
                return data
            elif response.status_code == 404:
                return []
            else:
                return []
    except httpx.HTTPError:
        return []
    except Exception:
        return []


_slug_non_alnum = re.compile(r"[^a-z0-9]+")
_slug_multi_underscore = re.compile(r"_+")


def slugify(text: str, *, max_len: int = 40) -> str:
    t = text.lower()
    t = _slug_non_alnum.sub("_", t)
    t = _slug_multi_underscore.sub("_", t).strip("_")
    if len(t) > max_len:
        t = t[:max_len].rstrip("_")
    return t or "item"


def normalize_nager_item(item: Dict[str, Any], country: str) -> Dict[str, Any]:
    title = str(item.get("localName") or item.get("name") or "").strip() or "Holiday"
    date_iso = str(item.get("date") or "")[:10]
    slug = slugify(title)
    source_id = f"nager_{country}_{date_iso}_{slug}"
    return {
        "title": title,
        "date": date_iso,
        "type": "holiday",
        "status": "todo",
        "source": "nager",
        "meta": {"source_id": source_id},
    }
