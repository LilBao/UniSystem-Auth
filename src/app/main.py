from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.controllers.auth_controller import router as auth_router
from app.core.config import get_settings
from app.core.database import ensure_schema_migrations
from app.core.error_codes import ErrorCode, get_error
from app.core.exceptions import AppError


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await ensure_schema_migrations()
    yield


_settings = get_settings()
app = FastAPI(title=_settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    error = get_error(ErrorCode.VALIDATION_ERROR)
    return JSONResponse(
        status_code=error.http_status,
        content={
            "errorCode": error.error_code,
            "code": ErrorCode.VALIDATION_ERROR.value,
            "message": error.message,
            "details": jsonable_encoder(exc.errors()),
        },
    )


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "errorCode": exc.error_code,
            "code": exc.code.value,
            "message": exc.message,
        },
    )


@app.exception_handler(NotImplementedError)
async def handle_not_implemented(_: Request, exc: NotImplementedError) -> JSONResponse:
    error = get_error(ErrorCode.NOT_IMPLEMENTED)
    return JSONResponse(
        status_code=error.http_status,
        content={
            "errorCode": error.error_code,
            "code": ErrorCode.NOT_IMPLEMENTED.value,
            "message": str(exc) or error.message,
        },
    )


@app.get("/health", tags=["System"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "auth"}
