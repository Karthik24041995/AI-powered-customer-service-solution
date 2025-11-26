"""Authentication API endpoints."""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import User, SubscriptionTier
from backend.auth.service import AuthService
from backend.auth.dependencies import get_current_user, get_current_active_user
from backend.auth.schemas import (
    UserCreate, UserLogin, UserResponse, UserUpdate,
    Token, RefreshToken, PasswordChange, PasswordReset, PasswordResetConfirm,
    SubscriptionResponse, SubscriptionUpdate, SessionResponse
)
from backend.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


def get_client_info(request: Request) -> dict:
    """Extract client information from request."""
    return {
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent")
    }


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Register a new user account.
    
    - Creates user with hashed password
    - Creates default free subscription
    - Returns access and refresh tokens
    """
    try:
        user = AuthService.create_user(
            db=db,
            email=user_data.email,
            password=user_data.password,
            full_name=user_data.full_name
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # Create session and get tokens
    client_info = get_client_info(request)
    access_token, refresh_token, _ = AuthService.create_session(
        db=db,
        user=user,
        device_name="Web Browser",
        device_type="web",
        ip_address=client_info["ip_address"],
        user_agent=client_info["user_agent"]
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.post("/login", response_model=Token)
async def login(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return tokens.
    
    - Validates email and password
    - Creates new session
    - Returns access and refresh tokens
    """
    user = AuthService.authenticate_user(
        db=db,
        email=login_data.email,
        password=login_data.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled"
        )
    
    # Create session
    client_info = get_client_info(request)
    access_token, refresh_token, _ = AuthService.create_session(
        db=db,
        user=user,
        device_name=login_data.device_name or "Web Browser",
        device_type=login_data.device_type or "web",
        ip_address=client_info["ip_address"],
        user_agent=client_info["user_agent"]
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    token_data: RefreshToken,
    db: Session = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    
    - Validates refresh token
    - Issues new access and refresh tokens
    - Invalidates old refresh token
    """
    result = AuthService.refresh_session(db, token_data.refresh_token)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token, refresh_token = result
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.post("/logout")
async def logout(
    token_data: RefreshToken,
    db: Session = Depends(get_db)
):
    """
    Logout and invalidate the current session.
    """
    success = AuthService.logout_session(db, token_data.refresh_token)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid session"
        )
    
    return {"message": "Successfully logged out"}


@router.post("/logout-all")
async def logout_all(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Logout from all devices/sessions.
    """
    count = AuthService.logout_all_sessions(db, current_user.id)
    return {"message": f"Successfully logged out from {count} sessions"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user's profile information.
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        avatar_url=current_user.avatar_url,
        phone_number=current_user.phone_number,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        created_at=current_user.created_at,
        last_login=current_user.last_login,
        subscription_tier=current_user.subscription.tier.value if current_user.subscription else None,
        subscription_status=current_user.subscription.status.value if current_user.subscription else None
    )


@router.patch("/me", response_model=UserResponse)
async def update_current_user_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile information.
    """
    user = AuthService.update_user(
        db=db,
        user=current_user,
        full_name=update_data.full_name,
        phone_number=update_data.phone_number,
        avatar_url=update_data.avatar_url
    )
    
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        phone_number=user.phone_number,
        is_active=user.is_active,
        is_verified=user.is_verified,
        created_at=user.created_at,
        last_login=user.last_login,
        subscription_tier=user.subscription.tier.value if user.subscription else None,
        subscription_status=user.subscription.status.value if user.subscription else None
    )


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Change current user's password.
    """
    success = AuthService.change_password(
        db=db,
        user=current_user,
        current_password=password_data.current_password,
        new_password=password_data.new_password
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    return {"message": "Password changed successfully"}


@router.post("/password-reset")
async def request_password_reset(
    reset_data: PasswordReset,
    db: Session = Depends(get_db)
):
    """
    Request a password reset email.
    
    Note: Always returns success to prevent email enumeration.
    """
    token = AuthService.initiate_password_reset(db, reset_data.email)
    
    # In production, send email with reset link
    # For now, just log it (don't expose the token in response)
    if token:
        logger.info(f"Password reset requested for: {reset_data.email}")
    
    return {"message": "If an account exists with this email, a reset link has been sent"}


@router.post("/password-reset/confirm")
async def confirm_password_reset(
    reset_data: PasswordResetConfirm,
    db: Session = Depends(get_db)
):
    """
    Confirm password reset with token.
    """
    success = AuthService.confirm_password_reset(
        db=db,
        token=reset_data.token,
        new_password=reset_data.new_password
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    return {"message": "Password reset successful"}


@router.post("/verify-email/{token}")
async def verify_email(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Verify user's email with token.
    """
    success = AuthService.verify_email(db, token)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )
    
    return {"message": "Email verified successfully"}


# Session management
@router.get("/sessions", response_model=List[SessionResponse])
async def get_sessions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get all active sessions for current user.
    """
    sessions = AuthService.get_user_sessions(db, current_user.id)
    return [
        SessionResponse(
            id=session.id,
            device_name=session.device_name,
            device_type=session.device_type,
            ip_address=session.ip_address,
            is_active=session.is_active,
            created_at=session.created_at,
            last_used_at=session.last_used_at
        )
        for session in sessions
    ]


# Subscription management
@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user's subscription details.
    """
    subscription = current_user.subscription
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subscription found"
        )
    
    return SubscriptionResponse(
        id=subscription.id,
        tier=subscription.tier.value,
        status=subscription.status.value,
        monthly_price=subscription.monthly_price,
        currency=subscription.currency,
        max_devices=subscription.max_devices,
        video_quality=subscription.video_quality,
        downloads_enabled=subscription.downloads_enabled,
        ads_enabled=subscription.ads_enabled,
        profiles_allowed=subscription.profiles_allowed,
        billing_cycle_start=subscription.billing_cycle_start,
        billing_cycle_end=subscription.billing_cycle_end,
        next_billing_date=subscription.next_billing_date
    )


@router.patch("/subscription", response_model=SubscriptionResponse)
async def update_subscription(
    update_data: SubscriptionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update subscription tier.
    
    Note: In production, this would integrate with a payment provider.
    """
    tier_map = {
        "free": SubscriptionTier.FREE,
        "basic": SubscriptionTier.BASIC,
        "standard": SubscriptionTier.STANDARD,
        "premium": SubscriptionTier.PREMIUM
    }
    
    tier = tier_map.get(update_data.tier.lower())
    if not tier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid subscription tier"
        )
    
    subscription = AuthService.update_subscription(db, current_user.id, tier)
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subscription found"
        )
    
    return SubscriptionResponse(
        id=subscription.id,
        tier=subscription.tier.value,
        status=subscription.status.value,
        monthly_price=subscription.monthly_price,
        currency=subscription.currency,
        max_devices=subscription.max_devices,
        video_quality=subscription.video_quality,
        downloads_enabled=subscription.downloads_enabled,
        ads_enabled=subscription.ads_enabled,
        profiles_allowed=subscription.profiles_allowed,
        billing_cycle_start=subscription.billing_cycle_start,
        billing_cycle_end=subscription.billing_cycle_end,
        next_billing_date=subscription.next_billing_date
    )


@router.post("/subscription/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Cancel current subscription.
    """
    success = AuthService.cancel_subscription(db, current_user.id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No subscription found"
        )
    
    return {"message": "Subscription cancelled successfully"}
