"""The API. Start it with: uvicorn app.main:create_app --factory --reload"""

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import accounts, db, emails, errors, schemas
from .config import Settings, load_settings
from .errors import ApiError

router = APIRouter(prefix="/v1")


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


AppSettings = Annotated[Settings, Depends(get_settings)]


def get_db(settings: AppSettings) -> Iterator[Any]:
    conn = db.connect(settings)
    try:
        yield conn
    finally:
        conn.close()


Database = Annotated[Any, Depends(get_db)]
Credentials = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]


def signed_in_user(conn: Database, credentials: Credentials) -> schemas.User:
    user = accounts.session_user(conn, credentials.credentials) if credentials else None
    if user is None:
        raise ApiError(401, "not_signed_in", "Sign in to continue.")
    return schemas.User(**user)


SignedIn = Annotated[schemas.User, Depends(signed_in_user)]


def require_role(role: schemas.Role):
    """Put this on every address that belongs to one role."""

    def check(user: SignedIn) -> schemas.User:
        if user.role != role:
            raise ApiError(403, "wrong_role", "This page belongs to another kind of account.")
        return user

    return Depends(check)


@router.get("/health")
def health(conn: Database) -> dict[str, str]:
    conn.execute("SELECT count(*) FROM schema_migrations").fetchone()
    return {"api": "ok", "database": "ok"}


@router.post("/auth/register", status_code=202)
def register(
    data: schemas.Registration, conn: Database, settings: AppSettings, tasks: BackgroundTasks
) -> schemas.Message:
    token = accounts.register(conn, settings, data.email, data.password, data.role)
    if token:
        email = emails.confirm_address(settings, data.email, token)
    else:
        email = emails.already_registered(settings, data.email)
    tasks.add_task(emails.send, settings, *email)
    return schemas.Message(message="Check your email to finish registering.")


@router.post("/auth/confirm-email")
def confirm_email(data: schemas.LinkToken, conn: Database) -> schemas.Message:
    accounts.confirm_email(conn, data.token)
    return schemas.Message(message="Your email address is confirmed.")


@router.post("/auth/sign-in")
def sign_in(
    data: schemas.SignIn, conn: Database, settings: AppSettings, tasks: BackgroundTasks
) -> schemas.Session:
    try:
        return schemas.Session(**accounts.sign_in(conn, settings, data.email, data.password))
    except accounts.NotConfirmed as e:
        if e.token:
            # Not through `tasks`: those are dropped when the answer is an error.
            emails.send(settings, *emails.confirm_address(settings, data.email, e.token))
        raise ApiError(
            403,
            "email_not_confirmed",
            "Confirm your email address first. "
            + (
                "We have sent you a new link."
                if e.token
                else "Use the link in the latest email we sent you."
            ),
        ) from None


@router.post("/auth/sign-out", status_code=204)
def sign_out(conn: Database, credentials: Credentials) -> None:
    if credentials:
        accounts.sign_out(conn, credentials.credentials)


@router.post("/auth/forgot-password", status_code=202)
def forgot_password(
    data: schemas.ForgotPassword, conn: Database, settings: AppSettings, tasks: BackgroundTasks
) -> schemas.Message:
    token = accounts.start_reset(conn, settings, data.email)
    if token:
        tasks.add_task(
            emails.send, settings, *emails.reset_password(settings, data.email, token)
        )
    return schemas.Message(message="If that address has an account, a link is on its way.")


@router.post("/auth/reset-password")
def reset_password(data: schemas.ResetPassword, conn: Database) -> schemas.Message:
    accounts.finish_reset(conn, data.token, data.password)
    return schemas.Message(message="Your password is changed. Sign in with the new one.")


@router.get("/me")
def me(user: SignedIn) -> schemas.User:
    return user


@router.get("/graduate/home")
def graduate_home(user: Annotated[schemas.User, require_role("graduate")]) -> schemas.User:
    return user


@router.get("/employer/home")
def employer_home(user: Annotated[schemas.User, require_role("employer")]) -> schemas.User:
    return user


@router.get("/admin/home")
def admin_home(user: Annotated[schemas.User, require_role("admin")]) -> schemas.User:
    return user


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # In production, run python -m app.migrate as a step of its own.
        if not settings.is_production:
            conn = db.connect(settings)
            try:
                db.migrate(conn)
            finally:
                conn.close()
        yield

    app = FastAPI(
        title="Placement Portal API",
        version="1",
        lifespan=lifespan,
        # Without this address, FastAPI also leaves out its /docs pages.
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.state.settings = settings
    errors.install(app)
    app.include_router(router)
    return app
