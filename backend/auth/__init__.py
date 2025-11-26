"""Authentication module for the AI Customer Service Agent."""
from backend.auth.service import AuthService
from backend.auth.dependencies import get_current_user, get_current_active_user, get_optional_user
from backend.auth.schemas import (
    UserCreate, UserLogin, UserResponse, UserUpdate,
    Token, TokenPayload, PasswordReset, PasswordResetConfirm
)

__all__ = [
    "AuthService",
    "get_current_user",
    "get_current_active_user",
    "get_optional_user",
    "UserCreate",
    "UserLogin",
    "UserResponse",
    "UserUpdate",
    "Token",
    "TokenPayload",
    "PasswordReset",
    "PasswordResetConfirm"
]
