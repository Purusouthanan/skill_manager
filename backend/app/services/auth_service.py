"""Authentication service for learner registration and login."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.learner_repository import LearnerRepository
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest


class AuthService:
    """Handles learner account registration and JWT login."""

    def __init__(self, db: Session) -> None:
        self.learner_repo = LearnerRepository(db)

    def register(self, payload: RegisterRequest) -> AuthResponse:
        """Register a new learner and return an access token (409 on duplicate email)."""
        existing = self.learner_repo.get_by_email(payload.email)
        if existing is not None:
            raise ConflictException(
                message="A learner with this email already exists.",
                code="CONFLICT",
            )

        learner = self.learner_repo.create(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
        )
        token = create_access_token(learner.learner_id)
        return AuthResponse(
            learner_id=learner.learner_id,
            full_name=learner.full_name,
            email=learner.email,
            access_token=token,
        )

    def login(self, payload: LoginRequest) -> AuthResponse:
        """Authenticate a learner by email and password."""
        learner = self.learner_repo.get_by_email(payload.email)
        if learner is None or not verify_password(payload.password, learner.password_hash):
            raise UnauthorizedException(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password.",
            )

        token = create_access_token(learner.learner_id)
        return AuthResponse(
            learner_id=learner.learner_id,
            full_name=learner.full_name,
            email=learner.email,
            access_token=token,
        )
