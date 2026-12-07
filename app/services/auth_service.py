
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


def register_user(db: Session, user_data: UserRegister) -> User:
    """
    Register a new user safely.
    """

    # 1. Check whether email already exists
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise ValueError("Email is already registered")

    # 2. Hash the user's password
    hashed_password = hash_password(user_data.password)

    # 3. Create new user object
    new_user = User(
        email=user_data.email,
        password_hash=hashed_password
    )

    try:
        # 4. Add user to database session
        db.add(new_user)

        # 5. Save changes in MySQL
        db.commit()

        # 6. Refresh generated database values
        db.refresh(new_user)

        return new_user

    except IntegrityError:
        # 7. Undo failed database transaction
        db.rollback()

        # 8. Check whether another request registered this email
        existing_user = db.query(User).filter(
            User.email == user_data.email
        ).first()

        if existing_user:
            raise ValueError("Email is already registered")

        # Re-raise unexpected database integrity errors
        raise



def login_user(db: Session, user_data: UserLogin) -> str:
    """
    Authenticate user and generate JWT token.
    """

    # 1. Find user by email
    user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    # 2. Check user existence and password
    if not user or not verify_password(
        user_data.password,
        user.password_hash
    ):
        raise ValueError("Invalid email or password")

    # 3. Check whether account is active
    if not user.is_active:
        raise ValueError("Invalid email or password")

    # 4. Generate JWT access token
    access_token = create_access_token(user.id)

    return access_token
