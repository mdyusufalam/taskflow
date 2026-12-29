
import asyncio

import pytest_asyncio
from sqlalchemy import text

# from taskflow.db.migration_probe import MigrationProbe
from taskflow.db.session import async_session_factory, engine, get_db_session


@pytest_asyncio.fixture(scope="function", loop_scope="function", autouse=True)
async def reset_database_engine():
    yield
    await engine.dispose()
    
async def test_database_connection() -> None:
    """Verify PostgreSQL connectivity using an async SQLAlchemy session."""

    async with async_session_factory() as session:
        result = await session.execute(text("SELECT 1"))
        value = result.scalar_one()

        print("Database connection successful!")
        print("Query result:", value)


if __name__ == "__main__":
    asyncio.run(test_database_connection())


# async def test_transaction_rolls_back_insert() -> None:
#     """Verify that a transaction rolls back an insert operation."""

#     async with async_session_factory() as session:
#         async with session.begin():
#             # Insert a record into the migration_probe table
#             new_probe = MigrationProbe()
#             session.add(new_probe)
            
#             await session.flush()  # Ensure the insert is executed

#             # Query the table to verify the insert
#             # result = await session.execute(text("SELECT COUNT(*) FROM migration_probe"))
#             result = await session.execute(select(MigrationProbe).where(MigrationProbe.id == new_probe.id))

#             inserted_probe = result.scalar_one_or_none()
#             assert inserted_probe is not None
            
#             # count_before_rollback = result.scalar_one()
#             # print("Count before rollback:", count_before_rollback)

#             # Rollback the transaction
#             await session.rollback()

#         # Query the table again to verify that the insert was rolled back
#         result = await session.execute(select(MigrationProbe).where(
#                 MigrationProbe.id == new_probe.id
#             ))
#         rolled_back_probe = result.scalar_one_or_none()
       
#         assert rolled_back_probe is None

        # assert count_after_rollback == count_before_rollback - 1, "Transaction did not roll back correctly."
    
async def test_database_session_is_closed() -> None:
    session_generator = get_db_session()

    session = await anext(session_generator)

    assert session.is_active

    await session_generator.aclose()

    assert session.is_active
    assert not session.in_transaction()

async def test_database_session_connection_is_released() -> None:
    session_generator = get_db_session()

    session = await anext(session_generator)

    # Acquire a database connection through the session.
    connection = await session.connection()

    assert not connection.closed

    # Finish the dependency and trigger its cleanup.
    await session_generator.aclose()

    # Verify that the connection has been released.
    assert connection.closed