import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from src.app.core.logging import request_id_var, user_id_var


class RequestTracingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        user_id = "anon"
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            try:
                from src.app.core.security import decode_token
                token = auth_header[7:]
                payload = decode_token(token)
                if payload and "sub" in payload:
                    user_id = payload["sub"]
            except:
                pass

        request_id_var.set(request_id)
        user_id_var.set(user_id)

        start_time = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - start_time) * 1000)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = str(duration_ms)

        return response
