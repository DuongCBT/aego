from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import CurrentUser
from api.dependencies.database import get_session
from api.schemas.auth import LoginRequest, LogoutRequest, MeResponse, RefreshRequest, TokenResponse
from api.schemas.common import ApiErrorResponse, ApiResponse
from application.services.auth_service import AuthService
from config.settings import Settings, get_settings
from domain.exceptions.errors import AccountLockedError, InvalidCredentialsError
from infrastructure.cache.redis_client import get_redis
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_user_repository import PostgresUserRepository
from infrastructure.security.redis_login_attempt_tracker import RedisLoginAttemptTracker
from infrastructure.security.redis_refresh_token_store import RedisRefreshTokenStore

router = APIRouter(prefix="/auth", tags=["auth"])


def _build_auth_service(session: AsyncSession, settings: Settings) -> AuthService:
    redis = get_redis()
    return AuthService(
        user_repository=PostgresUserRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
        refresh_token_store=RedisRefreshTokenStore(redis),
        login_attempt_tracker=RedisLoginAttemptTracker(
            redis,
            max_attempts=settings.max_failed_login_attempts,
            window_seconds=settings.lockout_duration_minutes * 60,
        ),
        settings=settings,
    )


@router.post(
    "/login",
    response_model=ApiResponse[TokenResponse],
    responses={
        401: {"model": ApiErrorResponse, "description": "Invalid credentials."},
        423: {"model": ApiErrorResponse, "description": "Account temporarily locked after repeated failed logins."},
        422: {"model": ApiErrorResponse, "description": "Request validation failed."},
    },
)
async def login(
    payload: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ApiResponse[TokenResponse]:
    service = _build_auth_service(session, settings)
    try:
        _, access_token, refresh_token, expires_in = await service.login(
            payload.email, payload.password
        )
    except InvalidCredentialsError as exc:
        # Failed-attempt audit rows must survive the rejected login.
        await session.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except AccountLockedError as exc:
        await session.commit()  # keep LOGIN_BLOCKED_LOCKED audit rows
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(
        data=TokenResponse(
            access_token=access_token, refresh_token=refresh_token, expires_in=expires_in
        )
    )


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh(
    payload: RefreshRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ApiResponse[TokenResponse]:
    service = _build_auth_service(session, settings)
    try:
        _, access_token, refresh_token, expires_in = await service.refresh(payload.refresh_token)
    except InvalidCredentialsError as exc:
        await session.commit()  # keep TOKEN_REUSE_DETECTED audit rows
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(
        data=TokenResponse(
            access_token=access_token, refresh_token=refresh_token, expires_in=expires_in
        )
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: LogoutRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    service = _build_auth_service(session, settings)
    await service.logout(current_user, payload.refresh_token)
    await session.commit()


@router.get("/me", response_model=ApiResponse[MeResponse])
async def me(current_user: CurrentUser) -> ApiResponse[MeResponse]:
    return ApiResponse(data=MeResponse.from_user(current_user))
