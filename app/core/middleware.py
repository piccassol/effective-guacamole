"""
Custom middleware for request logging, rate limiting, and request tracking.
"""

import time
import logging
from typing import Callable, Optional
from collections import defaultdict

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all incoming requests with timing information."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.perf_counter()
        
        # Generate request ID
        request_id = request.headers.get("X-Request-ID", str(time.time_ns()))
        
        # Add request ID to state for access in route handlers
        request.state.request_id = request_id
        
        # Process request
        response = await call_next(request)
        
        # Calculate duration
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        # Log request details
        logger.info(
            f"{request.method} {request.url.path} "
            f"status={response.status_code} "
            f"duration={duration_ms:.2f}ms "
            f"request_id={request_id}"
        )
        
        # Add headers to response
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Simple in-memory rate limiting middleware.
    For production, use Redis-backed rate limiting.
    """
    
    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_size = 60  # seconds
        self.requests: dict[str, list[float]] = defaultdict(list)
    
    def _get_client_id(self, request: Request) -> str:
        """Extract client identifier from request."""
        # Check for API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"api:{api_key[:16]}"
        
        # Fall back to IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return f"ip:{forwarded.split(',')[0].strip()}"
        
        client_host = request.client.host if request.client else "unknown"
        return f"ip:{client_host}"
    
    def _is_rate_limited(self, client_id: str) -> tuple[bool, int]:
        """Check if client is rate limited. Returns (is_limited, remaining)."""
        now = time.time()
        window_start = now - self.window_size
        
        # Clean old requests
        self.requests[client_id] = [
            ts for ts in self.requests[client_id] if ts > window_start
        ]
        
        current_count = len(self.requests[client_id])
        remaining = max(0, self.requests_per_minute - current_count)
        
        if current_count >= self.requests_per_minute:
            return True, 0
        
        # Record this request
        self.requests[client_id].append(now)
        return False, remaining - 1
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks
        if request.url.path == "/health":
            return await call_next(request)
        
        client_id = self._get_client_id(request)
        is_limited, remaining = self._is_rate_limited(client_id)
        
        if is_limited:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": self.window_size,
                },
                headers={
                    "Retry-After": str(self.window_size),
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                },
            )
        
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        
        return response


class APIKeyMiddleware(BaseHTTPMiddleware):
    """Validate API key for protected routes."""
    
    def __init__(
        self,
        app,
        protected_paths: Optional[list[str]] = None,
        header_name: str = "X-API-Key",
    ):
        super().__init__(app)
        self.protected_paths = protected_paths or []
        self.header_name = header_name
    
    def _is_protected(self, path: str) -> bool:
        """Check if path requires API key."""
        return any(path.startswith(p) for p in self.protected_paths)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not self._is_protected(request.url.path):
            return await call_next(request)
        
        api_key = request.headers.get(self.header_name)
        
        if not api_key:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "API key required"},
            )
        
        # Validate API key (implement your validation logic)
        # For now, just check format
        if not api_key.startswith("ark_"):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid API key"},
            )
        
        # Add API key to request state
        request.state.api_key = api_key
        
        return await call_next(request)
