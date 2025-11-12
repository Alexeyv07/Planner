import httpx
from src.app.core.config import settings

def create_http_client(request_id: str = None) -> httpx.AsyncClient:
    """
    Создает настроенный HTTP-клиент с таймаутами и лимитами.
    """
    timeout = max(1, min(settings.HTTP_TIMEOUT, 60))
    max_connections = max(1, min(settings.HTTP_MAX_CONNECTIONS, 100))

    headers = {"Accept": "application/json"}
    if request_id:
        headers["X-Request-ID"] = request_id

    return httpx.AsyncClient(
        timeout=timeout,
        limits=httpx.Limits(
            max_connections=max_connections,
            max_keepalive_connections=5
        ),
        headers=headers
    )

