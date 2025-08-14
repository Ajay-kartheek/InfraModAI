from google.auth.transport import requests
from google.oauth2 import id_token
from google.auth.exceptions import GoogleAuthError
from fastapi import HTTPException, status
from app.config import settings
import logging

logger = logging.getLogger(__name__)


async def verify_google_token(token: str) -> dict:
    """
    Verify Google ID token and extract user information.
    
    Args:
        token: Google ID token string
        
    Returns:
        dict: User information from Google
        
    Raises:
        HTTPException: If token is invalid or verification fails
    """
    try:
        # Real Google token verification
        logger.info(f"🔍 Verifying token with Client ID: {settings.google_client_id}")
        idinfo = id_token.verify_oauth2_token(
            token, requests.Request(), settings.google_client_id
        )
        logger.info(f"✅ Token verification successful. Audience: {idinfo.get('aud')}")
        logger.info(f"👤 User attempting to login: {idinfo.get('email')}")

        # Verify the issuer
        if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid token issuer"
            )

        # Extract user information
        user_data = {
            'google_id': idinfo['sub'],
            'email': idinfo['email'],
            'name': idinfo.get('name', ''),
            'picture': idinfo.get('picture'),
            'email_verified': idinfo.get('email_verified', False)
        }

        if not user_data['email_verified']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not verified by Google"
            )

        # Note: OAuth app should be in Testing mode with restricted test users
        # If any Gmail user can authenticate, there's a Google OAuth console configuration issue
        logger.info(f"✅ User authenticated: {user_data['email']}")

        logger.info(f"Successfully verified Google token for user: {user_data['email']}")
        return user_data

    except ValueError as e:
        logger.error(f"Invalid Google token: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token format"
        )
    except GoogleAuthError as e:
        logger.error(f"Google auth error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verification failed"
        )
    except Exception as e:
        logger.error(f"Unexpected error during token verification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error"
        )