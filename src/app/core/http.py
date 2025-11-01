import httpx
from src.app.core.config import settings

def create_http_client() -> httpx.AsyncClient:
    """
    Создает настроенный HTTP-клиент с таймаутами и лимитами.
    """
    timeout = max(1, min(settings.HTTP_TIMEOUT, 60))
    max_connections = max(1, min(settings.HTTP_MAX_CONNECTIONS, 100))

    return httpx.AsyncClient(
        timeout=settings.HTTP_TIMEOUT,
        limits=httpx.Limits(
            max_connections=settings.HTTP_MAX_CONNECTIONS,
            max_keepalive_connections=5
        ),
        headers={"Accept": "application/json"}
    )

