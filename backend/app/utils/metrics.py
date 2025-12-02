"""Prometheus metrics utilities."""
from prometheus_client import Counter, Histogram, Gauge

# Define some basic metrics
request_count = Counter('http_requests_total', 'Total HTTP requests')
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration')
active_connections = Gauge('active_connections', 'Active WebSocket connections')