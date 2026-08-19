"""Global exception handlers.

Converts the custom exceptions in app.base.exceptions into consistent JSON
error responses. Registered once via register_exception_handlers(app) in
app.main.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.base.exceptions import (
    AlreadyExistsException,
    AuthenticationException,
    AuthorizationException,
    BaseAppException,
    ConfigurationException,
    DatabaseException,
    ExportException,
    ExternalServiceException,
    FileProcessingException,
    ImportException,
    NotFoundException,
    ServiceException,
    ValidationException,
)

logger = logging.getLogger(__name__)


async def not_found_exception_handler(
    request: Request, exc: NotFoundException
) -> JSONResponse:
    logger.warning(f"Resource not found: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "Not Found",
            "detail": exc.message,
            "type": "not_found_error",
        },
    )


async def already_exists_exception_handler(
    request: Request, exc: AlreadyExistsException
) -> JSONResponse:
    logger.warning(f"Resource conflict: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"error": "Conflict", "detail": exc.message, "type": "conflict_error"},
    )


async def validation_exception_handler(
    request: Request, exc: ValidationException
) -> JSONResponse:
    logger.warning(f"Validation error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "detail": exc.message,
            "type": "validation_error",
        },
    )


async def authentication_exception_handler(
    request: Request, exc: AuthenticationException
) -> JSONResponse:
    logger.warning(f"Authentication failed: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "error": "Authentication Failed",
            "detail": exc.message,
            "type": "authentication_error",
        },
    )


async def authorization_exception_handler(
    request: Request, exc: AuthorizationException
) -> JSONResponse:
    logger.warning(f"Authorization failed: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={
            "error": "Forbidden",
            "detail": exc.message,
            "type": "authorization_error",
        },
    )


async def database_exception_handler(
    request: Request, exc: DatabaseException
) -> JSONResponse:
    logger.error(f"Database error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "A database error occurred",
            "type": "database_error",
        },
    )


async def service_exception_handler(
    request: Request, exc: ServiceException
) -> JSONResponse:
    logger.error(f"Service error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "A service error occurred",
            "type": "service_error",
        },
    )


async def file_processing_exception_handler(
    request: Request, exc: FileProcessingException
) -> JSONResponse:
    logger.error(f"File processing error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "File Processing Error",
            "detail": exc.message,
            "type": "file_processing_error",
        },
    )


async def import_exception_handler(
    request: Request, exc: ImportException
) -> JSONResponse:
    logger.error(f"Import error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Import Error",
            "detail": exc.message,
            "type": "import_error",
        },
    )


async def export_exception_handler(
    request: Request, exc: ExportException
) -> JSONResponse:
    logger.error(f"Export error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Export Error",
            "detail": exc.message,
            "type": "export_error",
        },
    )


async def configuration_exception_handler(
    request: Request, exc: ConfigurationException
) -> JSONResponse:
    logger.error(f"Configuration error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Configuration Error",
            "detail": "Application configuration error",
            "type": "configuration_error",
        },
    )


async def external_service_exception_handler(
    request: Request, exc: ExternalServiceException
) -> JSONResponse:
    logger.error(f"External service error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "External Service Error",
            "detail": "External service is unavailable",
            "type": "external_service_error",
        },
    )


async def base_app_exception_handler(
    request: Request, exc: BaseAppException
) -> JSONResponse:
    """Catch-all for any BaseAppException subclass not handled above."""
    logger.error(f"Application error: {exc.message} - Path: {request.url.path}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Application Error",
            "detail": exc.message,
            "type": "application_error",
        },
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for any unhandled exception."""
    logger.error(
        f"Unhandled exception: {type(exc).__name__}: {str(exc)} "
        f"- Path: {request.url.path}",
        exc_info=True,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred",
            "type": "internal_error",
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers with the FastAPI app.

    Order matters: most specific exception types first, catch-alls last.
    Each call is typed against a narrow exception subclass rather than the
    base `Exception` FastAPI's stub expects, which mypy flags as a variance
    mismatch even though it's the documented, supported FastAPI pattern.
    """
    app.add_exception_handler(NotFoundException, not_found_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        AlreadyExistsException, already_exists_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(ValidationException, validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        AuthenticationException, authentication_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        AuthorizationException, authorization_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(DatabaseException, database_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(ServiceException, service_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        FileProcessingException, file_processing_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(ImportException, import_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(ExportException, export_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        ConfigurationException, configuration_exception_handler  # type: ignore[arg-type]
    )
    app.add_exception_handler(
        ExternalServiceException, external_service_exception_handler  # type: ignore[arg-type]
    )

    # Catch-all handlers (register last)
    app.add_exception_handler(BaseAppException, base_app_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, general_exception_handler)

    logger.info("Exception handlers registered successfully")
