from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
)
from app.models.user import User
from app.repositories.user import UserRepository
from app.repositories.refresh_token import RefreshTokenRepository
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.schemas.user import UserOut


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.token_repo = RefreshTokenRepository(session)

    async def register(self, data: RegisterRequest) -> tuple[UserOut, str, str]:
        if await self.user_repo.get_by_email(data.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )

        user = await self.user_repo.create(
            email=data.email,
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
        )

        access_token, refresh_token = await self._issue_tokens(user)
        return UserOut.model_validate(user), access_token, refresh_token

    async def login(self, data: LoginRequest) -> tuple[UserOut, str, str]:
        user = await self.user_repo.get_by_email(data.email)

        if not user or not verify_password(data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated",
            )

        access_token, refresh_token = await self._issue_tokens(user)
        return UserOut.model_validate(user), access_token, refresh_token

    async def refresh(self, raw_refresh_token: str) -> tuple[UserOut, str, str]:
        token_record = await self.token_repo.get_valid(raw_refresh_token)

        if not token_record:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        # Rotate: revoke old, issue new
        await self.token_repo.revoke(token_record)

        user = await self.user_repo.get_by_id(token_record.user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or deactivated",
            )

        access_token, refresh_token = await self._issue_tokens(user)
        return UserOut.model_validate(user), access_token, refresh_token

    async def logout(self, raw_refresh_token: str) -> None:
        token_record = await self.token_repo.get_valid(raw_refresh_token)
        if token_record:
            await self.token_repo.revoke(token_record)

    async def _issue_tokens(self, user: User) -> tuple[str, str]:
        access_token = create_access_token(str(user.id))
        raw_refresh = generate_refresh_token()
        await self.token_repo.create(user.id, raw_refresh)
        return access_token, raw_refresh
