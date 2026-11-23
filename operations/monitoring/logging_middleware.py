import time
import uuid
import json
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("structured_logger")
logger.setLevel(logging.INFO)

# Setup standard stream handler writing to stdout
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(handler)

class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("x-correlation-id") or str(uuid.uuid4())
        # Attach correlation ID to request state so controllers can access it
        request.state.correlation_id = correlation_id
        
        start_time = time.time()
        
        # Log incoming request
        incoming_log = {
            "event": "http_request_incoming",
            "correlation_id": correlation_id,
            "method": request.method,
            "url": str(request.url),
            "client_ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
        }
        logger.info(json.dumps(incoming_log))
        
        response = await call_next(request)
        
        duration = time.time() - start_time
        
        # Feed to Prometheus metrics
        try:
            from operations.monitoring.metrics import metrics_manager
            if "/metrics" not in request.url.path and "/health" not in request.url.path:
                metrics_manager.record_request(request.method, request.url.path, response.status_code, duration)
        except Exception:
            pass
        
        # Log outgoing response
        outgoing_log = {
            "event": "http_request_outgoing",
            "correlation_id": correlation_id,
            "status_code": response.status_code,
            "duration_ms": round(duration * 1000, 2),
        }
        logger.info(json.dumps(outgoing_log))
        
        # Inject correlation ID header in response
        response.headers["X-Correlation-ID"] = correlation_id
        
        return response
