

from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column

from taskflow.db.base import Base


class MigrationProbe(Base):
    """Temporary model used to verify Alembic model discovery."""
    __tablename__ = "migration_probe"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="Primary key for the migration_probe table.")  