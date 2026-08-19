"""Custom exceptions for the application.

All exceptions are generic and reusable across any domain module added
on top of this template.
"""


class BaseAppException(Exception):
    """Base class for all application-specific exceptions."""

    message: str = "Application error occurred"

    def __init__(self, message: str | None = None):
        if message:
            self.message = message
        super().__init__(self.message)


class DatabaseException(BaseAppException):
    """Raised when database operations fail."""

    message = "Database operation failed"


class NotFoundException(BaseAppException):
    """Raised when a requested resource is not found."""

    message = "Resource not found"


class AlreadyExistsException(BaseAppException):
    """Raised when trying to create a resource that already exists."""

    message = "Resource already exists"


class ValidationException(BaseAppException):
    """Raised when data validation fails."""

    message = "Data validation failed"


class ServiceException(BaseAppException):
    """Raised when service operations fail."""

    message = "Service operation failed"


class BusinessLogicException(BaseAppException):
    """Raised when business rules are violated."""

    message = "Business logic violation"


class FileProcessingException(BaseAppException):
    """Raised when file processing operations fail."""

    message = "File processing failed"


class ImportException(BaseAppException):
    """Raised when data import operations fail."""

    message = "Data import failed"


class ExportException(BaseAppException):
    """Raised when data export operations fail."""

    message = "Data export failed"


class AuthenticationException(BaseAppException):
    """Raised when authentication fails."""

    message = "Authentication failed"


class AuthorizationException(BaseAppException):
    """Raised when authorization fails."""

    message = "Authorization failed"


class ConfigurationException(BaseAppException):
    """Raised when configuration is invalid or missing."""

    message = "Configuration error"


class ExternalServiceException(BaseAppException):
    """Raised when external service calls fail."""

    message = "External service error"
