"""Exception types and FastAPI handlers."""
from __future__ import annotations

import uuid

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import get_logger


log = get_logger("mediaforge.errors")


class MediaForgeError(Exception):
    """Base error for all MediaForge-defined business errors."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "mediaforge_error"

    def __init__(self, message: str = "mediaforge error", *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


class NotFoundError(MediaForgeError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class AuthError(MediaForgeError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthorized"


class PermissionError_(MediaForgeError):  # noqa: A001 (shadow builtin)
    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden"


class ValidationError(MediaForgeError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "validation_error"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(MediaForgeError)
    async def _mediaforge_error_handler(request: Request, exc: MediaForgeError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "request validation failed",
                    "details": exc.errors(),
                }
            },
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        rid = uuid.uuid4().hex
        log.exception("unhandled.exception", rid=rid, path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": {"code": "internal_error", "message": "internal error", "rid": rid}},
        )