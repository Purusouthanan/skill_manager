"""Standardized domain exceptions and FastAPI error handlers."""

from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppException(Exception):
    """Base application exception rendered in the standard error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []
        super().__init__(message)


class BadRequestException(AppException):
    """400 Bad Request for business rule violations."""

    def __init__(
        self,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(status.HTTP_400_BAD_REQUEST, code, message, details)


class UnauthorizedException(AppException):
    """401 Unauthorized for missing/invalid credentials or tokens."""

    def __init__(
        self,
        code: str = "UNAUTHORIZED",
        message: str = "Authentication credentials are missing or invalid.",
    ) -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, code, message)


class ForbiddenException(AppException):
    """403 Forbidden for accessing another learner's resource."""

    def __init__(
        self,
        code: str = "FORBIDDEN",
        message: str = "You do not have permission to access this resource.",
    ) -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, code, message)


class NotFoundException(AppException):
    """404 Not Found when a referenced entity does not exist."""

    def __init__(
        self,
        message: str = "Requested resource was not found.",
        code: str = "NOT_FOUND",
    ) -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, code, message)


class ConflictException(AppException):
    """409 Conflict for duplicate email, skill, or course entries."""

    def __init__(
        self,
        message: str = "Resource already exists.",
        code: str = "CONFLICT",
    ) -> None:
        super().__init__(status.HTTP_409_CONFLICT, code, message)


def _error_payload(
    code: str, message: str, details: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register uniform JSON error handlers on the FastAPI application."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_payload(
                "VALIDATION_ERROR",
                "Request validation failed.",
                details,
            ),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        _request: Request, exc: HTTPException
    ) -> JSONResponse:
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
        }
        code = code_map.get(exc.status_code, "HTTP_ERROR")
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(code, str(exc.detail)),
        )
