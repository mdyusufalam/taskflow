
from collections.abc import AsyncGenerator

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from taskflow.core.config import Settings

settings = Settings()

# Databae connection URL for PostgreSQL using asyncpg driver.

# alternative 1:

# old way of constructing the DATABASE_URL, which is less safe and less flexible.

# DATABASE_URL = (
#     f"postgresql+asyncpg://{settings.database_user}:"
#     f"{settings.database_password}@{settings.database_host}:"
#     f"{settings.database_port}/{settings.database_name}"
# )



# alternative 2: 
# Safely construct the PostgreSQL connection URL.
DATABASE_URL = URL.create(
    drivername="postgresql+asyncpg",
    username=settings.database_user,
    password=settings.database_password,
    host=settings.database_host,
    port=settings.database_port,
    database=settings.database_name,
)


# One shared asynchronous engine for the application process.
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.app_debug,
    pool_pre_ping=True,
)

# Factory for creating independent asynchronous sessions.
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session and close it after use."""

    async with async_session_factory() as session:
        yield session