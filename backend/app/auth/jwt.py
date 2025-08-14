from datetime import datetime, timedelta
from typing import Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.security import create_access_token, create_refresh_token, verify_token
from app.core.database import get_db
from app.models.user import User
from app.models.report import UserSession
from app.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def create_tokens_for_user(user: User, db: AsyncSession) -> tuple[str, str]:
    """
    Create access and refresh tokens for a user.
    
    Args:
        user: User model instance
        db: Database session
        
    Returns:
        tuple: (access_token, refresh_token)
    """
    # Create access token
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": user.role.value}
    )
    
    # Create refresh token
    refresh_token = create_refresh_token(
        data={"sub": str(user.id), "email": user.email}
    )
    
    # Store refresh token in database
    session = UserSession(
        id=uuid.uuid4(),
        user_id=user.id,
        refresh_token=refresh_token,
        expires_at=datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
    )
    db.add(session)
    await db.commit()
    
    logger.info(f"Created new tokens for user: {user.email}")
    return access_token, refresh_token


async def revoke_refresh_token(refresh_token: str, db: AsyncSession) -> bool:
    """
    Revoke a refresh token.
    
    Args:
        refresh_token: Token to revoke
        db: Database session
        
    Returns:
        bool: True if token was found and revoked
    """
    result = await db.execute(
        select(UserSession).where(UserSession.refresh_token == refresh_token)
    )
    session = result.scalars().first()
    
    if session:
        session.is_revoked = True
        await db.commit()
        logger.info(f"Revoked refresh token for user_id: {session.user_id}")
        return True
    
    return False


async def rotate_refresh_token(old_token: str, db: AsyncSession) -> tuple[Optional[str], Optional[str]]:
    """
    Rotate a refresh token (revoke old, create new).
    
    Args:
        old_token: Old refresh token
        db: Database session
        
    Returns:
        tuple: (new_access_token, new_refresh_token) or (None, None) if invalid
    """
    # Verify the old token
    try:
        payload = verify_token(old_token, "refresh")
        user_id = payload.get("sub")
        
        if not user_id:
            return None, None
            
        # Get the session
        result = await db.execute(
            select(UserSession).where(
                UserSession.refresh_token == old_token,
                UserSession.is_revoked == False,
                UserSession.expires_at > datetime.utcnow()
            )
        )
        session = result.scalars().first()
        
        if not session:
            return None, None
            
        # Get the user
        result = await db.execute(
            select(User).where(User.id == uuid.UUID(user_id), User.is_active == True)
        )
        user = result.scalars().first()
        
        if not user:
            return None, None
            
        # Revoke old token
        session.is_revoked = True
        
        # Create new tokens
        new_access_token, new_refresh_token = await create_tokens_for_user(user, db)
        
        return new_access_token, new_refresh_token
        
    except Exception as e:
        logger.error(f"Error rotating refresh token: {e}")
        return None, None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current user from JWT token.
    
    Args:
        credentials: Authorization credentials
        db: Database session
        
    Returns:
        User: Current user
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    try:
        payload = verify_token(credentials.credentials, "access")
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        # Get user from database
        result = await db.execute(
            select(User).where(User.id == uuid.UUID(user_id), User.is_active == True)
        )
        user = result.scalars().first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        # Update last login
        user.last_login_at = datetime.utcnow()
        await db.commit()
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def require_role(required_role: str):
    """
    Dependency to require specific user role.
    
    Args:
        required_role: Required role (admin, operator, viewer)
        
    Returns:
        Function that checks user role
    """
    role_hierarchy = {"admin": 3, "operator": 2, "viewer": 1}
    
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role_level = role_hierarchy.get(current_user.role.value, 0)
        required_role_level = role_hierarchy.get(required_role, 999)
        
        if user_role_level < required_role_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
            
        return current_user
    
    return role_checker