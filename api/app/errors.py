"""Every error leaves the API in one shape:

{"error": {"code": "...", "message": "...", "fields": {"email": "..."}}}
"""

import logging
import traceback

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

log = logging.getLogger("portal")

FIELD_MESSAGES = {
    "role": "Choose graduate or employer.",
    "email": "Enter a valid email address, such as name@example.com.",
    "password": "Use 10 to 128 characters.",
}


class ApiError(Exception):
    def __init__(
        self, status: int, code: str, message: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers


def body(
    status: int,
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error = {"code": code, "message": message, "fields": fields or {}}
    return JSONResponse({"error": error}, status_code=status, headers=headers)


def log_failure(what: str, error: BaseException) -> None:
    """Log where something failed, without the error's own text: that can repeat
    an email address or other personal data."""
    frames = traceback.extract_tb(error.__traceback__)
    where = " > ".join(f"{f.name} ({f.filename}:{f.lineno})" for f in frames[-6:])
    log.error("%s: %s at %s", what, type(error).__name__, where)


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(_: Request, e: ApiError) -> JSONResponse:
        return body(e.status, e.code, e.message, headers=e.headers)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, e: RequestValidationError) -> JSONResponse:
        names = [str(err["loc"][-1]) for err in e.errors() if len(err["loc"]) > 1]
        fields = {n: FIELD_MESSAGES.get(n, "Check this value.") for n in names}
        return body(422, "invalid_input", "Some of the details need fixing.", fields)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, e: HTTPException) -> JSONResponse:
        return body(e.status_code, "http_error", str(e.detail), headers=e.headers)

    # A middleware, not an exception handler: for those, the web server also logs the
    # full error text.
    @app.middleware("http")
    async def unexpected(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as e:
            log_failure(f"{request.method} {request.url.path} failed", e)
            return body(500, "server_error", "Something went wrong. Try again later.")
