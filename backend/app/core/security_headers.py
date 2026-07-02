"""
Adds standard security headers to every response. Not exhaustive (a full
security review would also tune CSP to the actual frontend's asset origins,
which needs frontend deployment details this backend doesn't own), but
these are the headers with no downside and clear, real protection.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        # HSTS only matters behind HTTPS (Nginx terminates TLS in this
        # deployment) — a no-op over plain HTTP, real protection once TLS
        # is in front.
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        return response
