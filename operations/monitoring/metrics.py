import time
from fastapi import APIRouter
from starlette.responses import Response

class MetricsManager:
    def __init__(self):
        self.request_count = {}
        self.request_latency = {}
        self.db_connections_active = 0
        self.failed_login_count = 0
        self.rate_limit_hits = 0

    def record_request(self, method: str, path: str, status_code: int, duration: float):
        key = (method, path, str(status_code))
        self.request_count[key] = self.request_count.get(key, 0) + 1
        
        # Simple moving average for latency
        old_val = self.request_latency.get(key, (0.0, 0))
        new_avg = (old_val[0] * old_val[1] + duration) / (old_val[1] + 1)
        self.request_latency[key] = (new_avg, old_val[1] + 1)

    def record_failed_login(self):
        self.failed_login_count += 1

    def record_rate_limit_hit(self):
        self.rate_limit_hits += 1

    def to_prometheus_format(self) -> str:
        lines = []
        
        # 1. http_requests_total
        lines.append("# HELP http_requests_total Total number of HTTP requests.")
        lines.append("# TYPE http_requests_total counter")
        for (method, path, status), count in self.request_count.items():
            lines.append(f'http_requests_total{{method="{method}",path="{path}",status="{status}"}} {count}')
            
        # 2. http_request_duration_seconds
        lines.append("# HELP http_request_duration_seconds Average HTTP request duration in seconds.")
        lines.append("# TYPE http_request_duration_seconds gauge")
        for (method, path, status), (latency, _) in self.request_latency.items():
            lines.append(f'http_request_duration_seconds{{method="{method}",path="{path}",status="{status}"}} {latency:.6f}')
            
        # 3. failed_logins_total
        lines.append("# HELP failed_logins_total Total number of failed login attempts.")
        lines.append("# TYPE failed_logins_total counter")
        lines.append(f"failed_logins_total {self.failed_login_count}")
        
        # 4. rate_limit_hits_total
        lines.append("# HELP rate_limit_hits_total Total number of rate limit hits.")
        lines.append("# TYPE rate_limit_hits_total counter")
        lines.append(f"rate_limit_hits_total {self.rate_limit_hits}")
        
        return "\n".join(lines) + "\n"

metrics_manager = MetricsManager()
router = APIRouter()

@router.get("/metrics")
def get_metrics():
    return Response(content=metrics_manager.to_prometheus_format(), media_type="text/plain")
