"""Shared FastAPI dependencies for authentication and authorization."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.models.learner import Learner

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_learner(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Learner:
    """Resolve and return the authenticated Learner from the Bearer JWT."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedException()

    learner_id = decode_access_token(credentials.credentials)
    if learner_id is None:
        raise UnauthorizedException()

    learner = db.get(Learner, learner_id)
    if learner is None:
        raise UnauthorizedException()

    return learner


def authorize_learner_access(learner_id: int, current_learner: Learner) -> None:
    """Ensure the authenticated learner matches the requested learner_id."""
    if current_learner.learner_id != learner_id:
        raise ForbiddenException(
            message="You are not authorized to access or modify another learner's profile."
        )
