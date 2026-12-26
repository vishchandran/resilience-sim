"""Contract-aligned banking HTTP error responses."""

from fastapi.responses import JSONResponse


ERRORS = {
    "MALFORMED_REQUEST": (
        400, "Malformed request",
        "The request could not be processed.", False,
    ),
    "AUTHENTICATION_REQUIRED": (
        401, "Authentication required",
        "A customer access token is required.", False,
    ),
    "AUTHENTICATION_REJECTED": (
        401, "Authentication rejected",
        "The access token was rejected.", False,
    ),
    "ACCESS_DENIED": (
        403, "Access denied",
        "Access to this resource is denied.", False,
    ),
    "RESOURCE_NOT_FOUND": (
        404, "Resource not found",
        "The requested resource was not found.", False,
    ),
    "VALIDATION_FAILED": (
        422, "Validation failed",
        "One or more request parameters are invalid.", False,
    ),
    "INTERNAL_ERROR": (
        500, "Internal error",
        "The request could not be completed.", False,
    ),
    "SERVICE_UNAVAILABLE": (
        503, "Service unavailable",
        "The service is temporarily unavailable.", True,
    ),
}


class BankingHTTPError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def problem_response(code, correlation_id):
    status, title, detail, retryable = ERRORS[code]

    headers = {
        "Cache-Control": "no-store",
        "X-Correlation-ID": correlation_id,
    }

    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"

    if status == 503:
        headers["Retry-After"] = "5"

    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        headers=headers,
        content={
            "type": "about:blank",
            "title": title,
            "status": status,
            "detail": detail,
            "code": code,
            "correlation_id": correlation_id,
            "retryable": retryable,
        },
    )
