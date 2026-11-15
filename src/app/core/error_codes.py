from enum import StrEnum
from http import HTTPStatus
from typing import Final, NamedTuple


class ErrorCode(StrEnum):
    BAD_REQUEST = "bad_request"
    VALIDATION_ERROR = "validation_error"
    UNAUTHORIZED = "unauthorized"
    TOKEN_EXPIRED = "token_expired"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    DUPLICATE_RESOURCE = "duplicate_resource"
    RATE_LIMITED = "rate_limited"
    INTERNAL_ERROR = "internal_error"
    NOT_IMPLEMENTED = "not_implemented"
    DATABASE_ERROR = "database_error"
    SERVICE_UNAVAILABLE = "service_unavailable"


class ErrorDefinition(NamedTuple):
    error_code: int
    http_status: int
    message: str


ERROR_CATALOG: Final[dict[ErrorCode, ErrorDefinition]] = {
    ErrorCode.BAD_REQUEST: ErrorDefinition(40000, HTTPStatus.BAD_REQUEST, "Bad request"),
    ErrorCode.VALIDATION_ERROR: ErrorDefinition(
        42200, HTTPStatus.UNPROCESSABLE_ENTITY, "Request validation failed"
    ),
    ErrorCode.UNAUTHORIZED: ErrorDefinition(
        40100, HTTPStatus.UNAUTHORIZED, "Authentication required"
    ),
    ErrorCode.TOKEN_EXPIRED: ErrorDefinition(
        40101, HTTPStatus.UNAUTHORIZED, "Authentication token expired"
    ),
    ErrorCode.FORBIDDEN: ErrorDefinition(40300, HTTPStatus.FORBIDDEN, "Forbidden"),
    ErrorCode.NOT_FOUND: ErrorDefinition(40400, HTTPStatus.NOT_FOUND, "Resource not found"),
    ErrorCode.CONFLICT: ErrorDefinition(40900, HTTPStatus.CONFLICT, "Resource conflict"),
    ErrorCode.DUPLICATE_RESOURCE: ErrorDefinition(
        40901, HTTPStatus.CONFLICT, "Resource already exists"
    ),
    ErrorCode.RATE_LIMITED: ErrorDefinition(
        42900, HTTPStatus.TOO_MANY_REQUESTS, "Too many requests"
    ),
    ErrorCode.INTERNAL_ERROR: ErrorDefinition(
        50000, HTTPStatus.INTERNAL_SERVER_ERROR, "Internal server error"
    ),
    ErrorCode.DATABASE_ERROR: ErrorDefinition(
        50001, HTTPStatus.INTERNAL_SERVER_ERROR, "Database operation failed"
    ),
    ErrorCode.NOT_IMPLEMENTED: ErrorDefinition(
        50100, HTTPStatus.NOT_IMPLEMENTED, "Feature is not implemented"
    ),
    ErrorCode.SERVICE_UNAVAILABLE: ErrorDefinition(
        50300, HTTPStatus.SERVICE_UNAVAILABLE, "Service temporarily unavailable"
    ),
}


def get_error(error_code: ErrorCode) -> ErrorDefinition:
    return ERROR_CATALOG[error_code]
