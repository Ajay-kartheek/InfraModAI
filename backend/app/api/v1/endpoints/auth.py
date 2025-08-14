from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
import uuid
import logging

from app.api.v1.deps import get_database
from app.auth.models import (
    GoogleLoginRequest, 
    TokenResponse, 
    RefreshTokenRequest, 
    UserResponse, 
    UserCreate
)
from app.auth.oauth import verify_google_token
from app.auth.jwt import create_tokens_for_user, rotate_refresh_token, revoke_refresh_token, get_current_user
from app.models.user import User
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("/google/login", response_model=TokenResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def google_login(
    request: Request,
    login_request: GoogleLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_database)
):
    """
    Authenticate user with Google ID token.
    
    Creates new user if doesn't exist, otherwise logs in existing user.
    Sets refresh token as httpOnly cookie.
    """
    try:
        # Verify Google token
        google_user_data = await verify_google_token(login_request.id_token)
        
        # Check if user exists
        result = await db.execute(
            select(User).where(User.google_id == google_user_data['google_id'])
        )
        user = result.scalars().first()
        
        if not user:
            # Create new user
            user_create = UserCreate(
                email=google_user_data['email'],
                name=google_user_data['name'],
                picture=google_user_data.get('picture'),
                google_id=google_user_data['google_id']
            )
            
            user = User(
                id=uuid.uuid4(),
                email=user_create.email,
                name=user_create.name,
                picture=user_create.picture,
                google_id=user_create.google_id,
                role=user_create.role,
                created_at=datetime.utcnow(),
                last_login_at=datetime.utcnow(),
                is_active=True
            )
            
            db.add(user)
            await db.commit()
            await db.refresh(user)
            logger.info(f"Created new user: {user.email}")
        
        else:
            # Update existing user info
            user.name = google_user_data['name']
            user.picture = google_user_data.get('picture')
            user.last_login_at = datetime.utcnow()
            user.updated_at = datetime.utcnow()
            await db.commit()
            logger.info(f"User logged in: {user.email}")
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User account is deactivated"
            )
        
        # Create tokens
        access_token, refresh_token = await create_tokens_for_user(user, db)
        
        # Set refresh token as httpOnly cookie
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=settings.environment == "production",
            samesite="lax",
            max_age=settings.refresh_token_expire_days * 24 * 60 * 60
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserResponse.from_orm(user)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Google login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def refresh_token(
    request: Request,
    refresh_request: RefreshTokenRequest,
    response: Response,
    db: AsyncSession = Depends(get_database)
):
    """
    Refresh access token using refresh token.
    
    Rotates refresh tokens for security.
    """
    try:
        # Rotate refresh token
        new_access_token, new_refresh_token = await rotate_refresh_token(
            refresh_request.refresh_token, db
        )
        
        if not new_access_token or not new_refresh_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        # Get user for response
        from app.core.security import verify_token
        payload = verify_token(new_refresh_token, "refresh")
        user_id = payload.get("sub")
        
        result = await db.execute(
            select(User).where(User.id == uuid.UUID(user_id))
        )
        user = result.scalars().first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        # Set new refresh token as cookie
        response.set_cookie(
            key="refresh_token",
            value=new_refresh_token,
            httponly=True,
            secure=settings.environment == "production",
            samesite="lax",
            max_age=settings.refresh_token_expire_days * 24 * 60 * 60
        )
        
        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserResponse.from_orm(user)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )


@router.post("/logout", status_code=204)
async def logout(
    logout_request: RefreshTokenRequest,
    response: Response,
    db: AsyncSession = Depends(get_database)
):
    """
    Logout user by revoking refresh token.
    """
    try:
        # Revoke refresh token
        await revoke_refresh_token(logout_request.refresh_token, db)
        
        # Clear cookie
        response.delete_cookie(key="refresh_token")
        
        return None
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        # Still return success even if token revocation fails
        response.delete_cookie(key="refresh_token")
        return None


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    """
    return UserResponse.from_orm(current_user)