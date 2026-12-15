import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth import decode_access_token
from app.database import get_db
from app.errors import APIError
from app.models import User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise APIError(401, "UNAUTHORIZED", "Please sign in again.")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise APIError(401, "UNAUTHORIZED", "Please sign in again.") from None
    # The user row is the source of business_id. The token cannot point at another tenant.
    user = db.get(User, user_id)
    if user is None:
        raise APIError(401, "UNAUTHORIZED", "Please sign in again.")
    token_business = payload.get("business_id")
    if token_business is not None and int(token_business) != user.business_id:
        raise APIError(401, "UNAUTHORIZED", "Please sign in again.")
    return user
