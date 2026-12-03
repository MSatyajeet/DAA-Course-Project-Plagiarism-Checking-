"""Authentication and user management API endpoints."""

import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, PasswordResetToken
from ..schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    Token,
    UserProfileUpdate,
    PasswordChange,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
)
from ..auth.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    generate_reset_token,
    hash_token,
)
from ..auth.dependencies import get_current_user
from ..config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    """Registers a new user and returns an access token."""
    existing_user = db.query(User).filter(User.email == user_in.email.lower()).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    hashed_pw = get_password_hash(user_in.password)
    new_user = User(
        email=user_in.email.lower(),
        full_name=user_in.full_name,
        hashed_password=hashed_pw,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access_token = create_access_token(data={"sub": str(new_user.id)})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(new_user)
    )


@router.post("/login", response_model=Token)
def login(login_in: UserLogin, db: Session = Depends(get_db)):
    """Authenticates user credentials and returns an access token."""
    user = db.query(User).filter(User.email == login_in.email.lower()).first()
    if not user or not verify_password(login_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Account is deactivated.")

    access_token = create_access_token(data={"sub": str(user.id)})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns profile information for the authenticated user."""
    return UserResponse.model_validate(current_user)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    profile_in: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Updates account details for the authenticated user."""
    if profile_in.full_name:
        current_user.full_name = profile_in.full_name
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.post("/change-password")
def change_password(
    pw_in: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Changes password for the currently authenticated user."""
    if not verify_password(pw_in.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password does not match.")

    current_user.hashed_password = get_password_hash(pw_in.new_password)
    db.commit()
    return {"message": "Password updated successfully."}


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """
    Initiates password reset process. Returns a neutral message to prevent user enumeration.
    In development mode or when SMTP is not configured, provides dev reset token for testing.
    """
    user = db.query(User).filter(User.email == req.email.lower()).first()
    dev_token_exposed = None

    if user:
        raw_token = generate_reset_token()
        token_hashed = hash_token(raw_token)
        expires = datetime.datetime.utcnow() + datetime.timedelta(hours=1)

        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hashed,
            expires_at=expires,
            is_used=False
        )
        db.add(reset_record)
        db.commit()

        if settings.DEV_MODE or not settings.SMTP_HOST:
            dev_token_exposed = raw_token

    return ForgotPasswordResponse(
        message="If this email is registered in our system, password reset instructions have been dispatched.",
        dev_reset_token=dev_token_exposed
    )


@router.post("/reset-password")
def reset_password(req: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Validates the reset token and updates the user's password."""
    token_hashed = hash_token(req.token)
    reset_entry = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hashed,
        PasswordResetToken.is_used == False,
        PasswordResetToken.expires_at > datetime.datetime.utcnow()
    ).first()

    if not reset_entry:
        raise HTTPException(status_code=400, detail="Invalid, expired, or already-used password reset token.")

    user = db.query(User).filter(User.id == reset_entry.user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="User account associated with this token not found.")

    user.hashed_password = get_password_hash(req.new_password)
    reset_entry.is_used = True
    db.commit()

    return {"message": "Password reset successfully. You may now log in with your new credentials."}


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    """Logs out user. JWT tokens are stateless, so client clears token."""
    return {"message": "Logged out successfully."}
