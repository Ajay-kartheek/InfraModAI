from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.user import User
from app.auth.jwt import get_current_user, require_role

# Database dependency
async def get_database() -> AsyncSession:
    async for db in get_db():
        yield db

# Authentication dependencies
async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Inactive user"
        )
    return current_user

# Role-based dependencies
async def get_admin_user(
    current_user: User = Depends(require_role("admin"))
) -> User:
    return current_user

async def get_operator_user(
    current_user: User = Depends(require_role("operator"))
) -> User:
    return current_user

async def get_viewer_user(
    current_user: User = Depends(require_role("viewer"))
) -> User:
    return current_user