"""Authentication service for user management and JWT handling."""
import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.database.models import (
    User, Subscription, UserSession,
    SubscriptionTier, SubscriptionStatus
)

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Token settings
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = 30
ALGORITHM = settings.algorithm
SECRET_KEY = settings.secret_key


class AuthService:
    """Service class for authentication operations."""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt."""
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def create_access_token(user_id: str, expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token."""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        }
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    def create_refresh_token(user_id: str) -> Tuple[str, datetime]:
        """Create a refresh token and return it with expiration time."""
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh",
            "jti": secrets.token_urlsafe(32)  # Unique token ID
        }
        token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return token, expire
    
    @staticmethod
    def decode_token(token: str) -> Optional[dict]:
        """Decode and validate a JWT token."""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except JWTError as e:
            logger.warning(f"Token decode error: {e}")
            return None
    
    @staticmethod
    def generate_verification_token() -> str:
        """Generate a secure verification token."""
        return secrets.token_urlsafe(32)
    
    # User operations
    @classmethod
    def create_user(
        cls,
        db: Session,
        email: str,
        password: str,
        full_name: Optional[str] = None
    ) -> User:
        """Create a new user with a default subscription."""
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            raise ValueError("User with this email already exists")
        
        # Create user
        user = User(
            email=email,
            hashed_password=cls.hash_password(password),
            full_name=full_name,
            verification_token=cls.generate_verification_token(),
            verification_token_expires=datetime.utcnow() + timedelta(hours=24)
        )
        db.add(user)
        db.flush()  # Get the user ID
        
        # Create default free subscription
        subscription = Subscription(
            user_id=user.id,
            tier=SubscriptionTier.FREE,
            status=SubscriptionStatus.TRIAL,
            monthly_price=0.0,
            max_devices=1,
            video_quality="720p",
            downloads_enabled=False,
            ads_enabled=True,
            profiles_allowed=1,
            billing_cycle_start=datetime.utcnow(),
            billing_cycle_end=datetime.utcnow() + timedelta(days=30)
        )
        db.add(subscription)
        db.commit()
        db.refresh(user)
        
        logger.info(f"Created new user: {email}")
        return user
    
    @classmethod
    def authenticate_user(
        cls,
        db: Session,
        email: str,
        password: str
    ) -> Optional[User]:
        """Authenticate a user by email and password."""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return None
        if not cls.verify_password(password, user.hashed_password):
            return None
        return user
    
    @classmethod
    def create_session(
        cls,
        db: Session,
        user: User,
        device_name: Optional[str] = None,
        device_type: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Tuple[str, str, UserSession]:
        """
        Create a new session for a user and return tokens.
        Returns: (access_token, refresh_token, session)
        """
        # Generate tokens
        access_token = cls.create_access_token(user.id)
        refresh_token, expires_at = cls.create_refresh_token(user.id)
        
        # Create session record
        session = UserSession(
            user_id=user.id,
            refresh_token=refresh_token,
            device_name=device_name or "Unknown Device",
            device_type=device_type or "web",
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires_at
        )
        db.add(session)
        
        # Update user's last login
        user.last_login = datetime.utcnow()
        
        db.commit()
        db.refresh(session)
        
        logger.info(f"Created session for user: {user.email}")
        return access_token, refresh_token, session
    
    @classmethod
    def refresh_session(
        cls,
        db: Session,
        refresh_token: str
    ) -> Optional[Tuple[str, str]]:
        """
        Refresh a session using a refresh token.
        Returns: (new_access_token, new_refresh_token) or None if invalid
        """
        # Decode the refresh token
        payload = cls.decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            return None
        
        # Find the session
        session = db.query(UserSession).filter(
            UserSession.refresh_token == refresh_token,
            UserSession.is_active == True
        ).first()
        
        if not session:
            return None
        
        # Check if expired
        if session.expires_at < datetime.utcnow():
            session.is_active = False
            db.commit()
            return None
        
        # Generate new tokens
        new_access_token = cls.create_access_token(session.user_id)
        new_refresh_token, new_expires_at = cls.create_refresh_token(session.user_id)
        
        # Update session
        session.refresh_token = new_refresh_token
        session.expires_at = new_expires_at
        session.last_used_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"Refreshed session for user: {session.user_id}")
        return new_access_token, new_refresh_token
    
    @classmethod
    def logout_session(cls, db: Session, refresh_token: str) -> bool:
        """Invalidate a session by refresh token."""
        session = db.query(UserSession).filter(
            UserSession.refresh_token == refresh_token
        ).first()
        
        if not session:
            return False
        
        session.is_active = False
        db.commit()
        
        logger.info(f"Logged out session: {session.id}")
        return True
    
    @classmethod
    def logout_all_sessions(cls, db: Session, user_id: str) -> int:
        """Invalidate all sessions for a user."""
        count = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).update({"is_active": False})
        
        db.commit()
        
        logger.info(f"Logged out {count} sessions for user: {user_id}")
        return count
    
    @classmethod
    def get_user_by_id(cls, db: Session, user_id: str) -> Optional[User]:
        """Get a user by ID."""
        return db.query(User).filter(User.id == user_id).first()
    
    @classmethod
    def get_user_by_email(cls, db: Session, email: str) -> Optional[User]:
        """Get a user by email."""
        return db.query(User).filter(User.email == email).first()
    
    @classmethod
    def update_user(
        cls,
        db: Session,
        user: User,
        full_name: Optional[str] = None,
        phone_number: Optional[str] = None,
        avatar_url: Optional[str] = None
    ) -> User:
        """Update user profile."""
        if full_name is not None:
            user.full_name = full_name
        if phone_number is not None:
            user.phone_number = phone_number
        if avatar_url is not None:
            user.avatar_url = avatar_url
        
        db.commit()
        db.refresh(user)
        return user
    
    @classmethod
    def change_password(
        cls,
        db: Session,
        user: User,
        current_password: str,
        new_password: str
    ) -> bool:
        """Change user password."""
        if not cls.verify_password(current_password, user.hashed_password):
            return False
        
        user.hashed_password = cls.hash_password(new_password)
        db.commit()
        
        logger.info(f"Password changed for user: {user.email}")
        return True
    
    @classmethod
    def initiate_password_reset(cls, db: Session, email: str) -> Optional[str]:
        """Initiate password reset and return reset token."""
        user = cls.get_user_by_email(db, email)
        if not user:
            return None
        
        reset_token = cls.generate_verification_token()
        user.reset_token = reset_token
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        
        db.commit()
        
        logger.info(f"Password reset initiated for: {email}")
        return reset_token
    
    @classmethod
    def confirm_password_reset(
        cls,
        db: Session,
        token: str,
        new_password: str
    ) -> bool:
        """Confirm password reset with token."""
        user = db.query(User).filter(
            User.reset_token == token,
            User.reset_token_expires > datetime.utcnow()
        ).first()
        
        if not user:
            return False
        
        user.hashed_password = cls.hash_password(new_password)
        user.reset_token = None
        user.reset_token_expires = None
        
        db.commit()
        
        logger.info(f"Password reset confirmed for: {user.email}")
        return True
    
    @classmethod
    def verify_email(cls, db: Session, token: str) -> bool:
        """Verify user email with token."""
        user = db.query(User).filter(
            User.verification_token == token,
            User.verification_token_expires > datetime.utcnow()
        ).first()
        
        if not user:
            return False
        
        user.is_verified = True
        user.verification_token = None
        user.verification_token_expires = None
        
        db.commit()
        
        logger.info(f"Email verified for: {user.email}")
        return True
    
    @classmethod
    def get_user_sessions(cls, db: Session, user_id: str) -> list:
        """Get all active sessions for a user."""
        return db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).all()
    
    # Subscription operations
    @classmethod
    def update_subscription(
        cls,
        db: Session,
        user_id: str,
        tier: SubscriptionTier
    ) -> Optional[Subscription]:
        """Update user's subscription tier."""
        subscription = db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).first()
        
        if not subscription:
            return None
        
        # Update tier and features based on tier
        subscription.tier = tier
        subscription.status = SubscriptionStatus.ACTIVE
        
        # Set features based on tier
        tier_features = {
            SubscriptionTier.FREE: {
                "monthly_price": 0.0,
                "max_devices": 1,
                "video_quality": "720p",
                "downloads_enabled": False,
                "ads_enabled": True,
                "profiles_allowed": 1
            },
            SubscriptionTier.BASIC: {
                "monthly_price": 8.99,
                "max_devices": 1,
                "video_quality": "720p",
                "downloads_enabled": True,
                "ads_enabled": True,
                "profiles_allowed": 1
            },
            SubscriptionTier.STANDARD: {
                "monthly_price": 14.99,
                "max_devices": 2,
                "video_quality": "1080p",
                "downloads_enabled": True,
                "ads_enabled": False,
                "profiles_allowed": 3
            },
            SubscriptionTier.PREMIUM: {
                "monthly_price": 19.99,
                "max_devices": 4,
                "video_quality": "4k",
                "downloads_enabled": True,
                "ads_enabled": False,
                "profiles_allowed": 5
            }
        }
        
        features = tier_features.get(tier, tier_features[SubscriptionTier.FREE])
        for key, value in features.items():
            setattr(subscription, key, value)
        
        # Update billing dates
        subscription.billing_cycle_start = datetime.utcnow()
        subscription.billing_cycle_end = datetime.utcnow() + timedelta(days=30)
        subscription.next_billing_date = datetime.utcnow() + timedelta(days=30)
        
        db.commit()
        db.refresh(subscription)
        
        logger.info(f"Updated subscription to {tier.value} for user: {user_id}")
        return subscription
    
    @classmethod
    def cancel_subscription(cls, db: Session, user_id: str) -> bool:
        """Cancel user's subscription."""
        subscription = db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).first()
        
        if not subscription:
            return False
        
        subscription.status = SubscriptionStatus.CANCELLED
        subscription.cancelled_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"Cancelled subscription for user: {user_id}")
        return True
