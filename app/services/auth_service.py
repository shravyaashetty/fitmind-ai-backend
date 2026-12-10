
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    get_refresh_token_expiry,
)


def register_user(db: Session, user_data: UserRegister) -> User:
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise ValueError("Email is already registered")

    new_user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except IntegrityError:
        db.rollback()
        raise ValueError("Email is already registered")


def login_user(db: Session, user_data: UserLogin) -> dict:
    user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if (
        not user
        or not verify_password(user_data.password, user.password_hash)
        or not user.is_active
    ):
        raise ValueError("Invalid email or password")

    access_token = create_access_token(user.id)
    refresh_token = generate_refresh_token()

    token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        expires_at=get_refresh_token_expiry()
    )

    db.add(token_record)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


def refresh_access_token(db: Session, refresh_token: str) -> dict:
    token_hash = hash_refresh_token(refresh_token)

    stored_token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash
    ).with_for_update().first()

    if not stored_token:
        raise ValueError("Invalid or expired refresh token")

    if stored_token.revoked_at is not None:
        raise ValueError("Invalid or expired refresh token")

    if stored_token.expires_at <= datetime.utcnow():
        raise ValueError("Invalid or expired refresh token")

    user = db.query(User).filter(
        User.id == stored_token.user_id
    ).first()

    if not user or not user.is_active:
        raise ValueError("Invalid or expired refresh token")

    # Rotate the refresh token: revoke the old one.
    stored_token.revoked_at = datetime.utcnow()

    new_refresh_token = generate_refresh_token()

    new_token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(new_refresh_token),
        expires_at=get_refresh_token_expiry()
    )

    db.add(new_token_record)

    new_access_token = create_access_token(user.id)

    db.commit()

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


def logout_user(db: Session, refresh_token: str) -> None:
    token_hash = hash_refresh_token(refresh_token)

    stored_token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash
    ).first()

    if stored_token and stored_token.revoked_at is None:
        stored_token.revoked_at = datetime.utcnow()
        db.commit()
