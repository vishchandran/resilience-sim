"""Contract-aligned gateway banking errors."""

from fastapi.responses import JSONResponse

ERRORS = {'MALFORMED_REQUEST': (400, False, 'Malformed request'), 'AUTHENTICATION_REQUIRED': (401, False, 'Authentication required'), 'AUTHENTICATION_REJECTED': (401, False, 'Authentication rejected'), 'ACCESS_DENIED': (403, False, 'Access denied'), 'RESOURCE_NOT_FOUND': (404, False, 'Resource not found'), 'VALIDATION_FAILED': (422, False, 'Validation failed'), 'RATE_LIMIT_EXCEEDED': (429, True, 'Rate limit exceeded'), 'INTERNAL_ERROR': (500, False, 'Internal error'), 'SERVICE_UNAVAILABLE': (503, True, 'Service unavailable'), 'UPSTREAM_TIMEOUT': (504, False, 'Upstream timeout')}


def problem(code, correlation_id, retry_after=None):
    status, retryable, title = ERRORS[code]

    headers = {
        "Cache-Control": "no-store",
        "X-Correlation-ID": correlation_id,
    }

    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"

    if status in (429, 503):
        headers["Retry-After"] = retry_after or "5"

    return JSONResponse(
        {
            "type": "about:blank",
            "title": title,
            "status": status,
            "detail": title,
            "code": code,
            "correlation_id": correlation_id,
            "retryable": retryable,
        },
        status_code=status,
        media_type="application/problem+json",
        headers=headers,
    )
