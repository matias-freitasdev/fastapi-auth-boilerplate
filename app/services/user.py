from app.core.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.repository.user import UserRepository
from app.schemas.user import CreateUser, LoginUser, TokenResponse, UserRead

# Hash fictício válido para manter tempo de resposta constante quando o e-mail não existe
DUMMY_HASH = "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW"


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def register(self, user_in: CreateUser) -> UserRead:
        email = self._normalize_email(user_in.email)

        if await self.repository.get_by_email(email):
            raise EmailAlreadyExistsError("E-mail já cadastrado")

        new_user = User(
            username=user_in.username.strip(),
            email=email,
            hash_password=await get_password_hash(user_in.password),
        )
        created_user = await self.repository.create(new_user)
        return UserRead.model_validate(created_user)

    async def login(self, user_in: LoginUser) -> TokenResponse:
        user = await self._authenticate_user(user_in.email, user_in.password)
        subject = user.email

        return TokenResponse(
            access_token=await create_access_token(subject),
            refresh_token=await create_refresh_token(subject),
            token_type="bearer",
        )

    async def _authenticate_user(self, raw_email: str, password: str) -> User:
        email = self._normalize_email(raw_email)
        user = await self.repository.get_by_email(email)

        password_hash = user.hash_password if user else DUMMY_HASH
        is_valid_password = await verify_password(password, password_hash)

        if not user or not is_valid_password:
            raise InvalidCredentialsError("E-mail ou senha inválidos")

        if hasattr(user, "is_active") and not user.is_active:
            raise InvalidCredentialsError("Conta inativa")

        return user

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()