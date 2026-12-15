from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user
from app.errors import APIError
from app.models import Business, User
from app.present import present_business, present_user
from app.schemas import AuthOut, LoginIn, RegisterIn

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_payload(user: User) -> dict:
    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": present_user(user),
        "business": present_business(user.business),
        "timezone": get_settings().timezone,
    }


@router.post("/register", response_model=AuthOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)) -> dict:
    if db.scalar(select(Business.id).where(Business.slug == body.slug)):
        raise APIError(409, "SLUG_TAKEN", "That booking link is already taken.")
    if db.scalar(select(User.id).where(User.email == body.email)):
        raise APIError(409, "EMAIL_TAKEN", "An account with that email already exists.")

    business = Business(name=body.business_name, slug=body.slug, phone=body.phone, plan="starter")
    db.add(business)
    db.flush()
    user = User(
        business_id=business.id,
        email=body.email,
        password_hash=hash_password(body.password),
        role="owner",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise APIError(409, "CONFLICT", "That email or booking link is already taken.") from None
    db.refresh(user)
    return _auth_payload(user)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(User).where(User.email == body.email))
    if user is None or not verify_password(body.password, user.password_hash):
        raise APIError(401, "INVALID_LOGIN", "Email or password is incorrect.")
    return _auth_payload(user)


@router.get("/me", response_model=AuthOut)
def me(user: User = Depends(get_current_user)) -> dict:
    return _auth_payload(user)
