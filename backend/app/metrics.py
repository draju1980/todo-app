from prometheus_client import Counter, Gauge, Histogram, Info

# API metrics
http_requests_total = Counter(
    "taskflow_http_requests_total",
    "Total HTTP requests",
    ["method", "route", "status"],
)

http_request_duration_seconds = Histogram(
    "taskflow_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0),
)

# Database metrics
db_query_duration_seconds = Histogram(
    "taskflow_db_query_duration_seconds",
    "Database query duration",
    ["operation"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5),
)

# Cache metrics
cache_requests_total = Counter(
    "taskflow_cache_requests_total",
    "Total cache requests",
    ["result"],
)

cache_operations_duration_seconds = Histogram(
    "taskflow_cache_operations_duration_seconds",
    "Cache operation duration",
    ["operation"],
)

# Job metrics
job_runs_total = Counter(
    "taskflow_job_runs_total",
    "Total job runs",
    ["job", "result"],
)

job_duration_seconds = Histogram(
    "taskflow_job_duration_seconds",
    "Job execution duration",
    ["job"],
)

queue_depth = Gauge(
    "taskflow_queue_depth",
    "Task queue depth",
)

# Version info
app_info = Info(
    "taskflow_build",
    "Application build information",
)
