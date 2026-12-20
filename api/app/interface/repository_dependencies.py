from functools import lru_cache
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.infrastructure.storage.postgres import get_db_session
from app.infrastructure.repositories.session_repository import DBSessionRepository
def get_db_session_repository(
    db_session:AsyncSession = Depends(get_db_session)
)->DBSessionRepository:
    return DBSessionRepository(db_session=db_session)

