"""
models.py – SQLAlchemy ORM model for the Student CRUD application.

Defines the `Student` table with the columns expected by the frontend:
  id, name, email, age, course, created_at, document_key (optional S3 key)
"""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase


# ---------------------------------------------------------------------------
# Base class (SQLAlchemy 2.x style)
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Student model
# ---------------------------------------------------------------------------

class Student(Base):
    """
    Represents a student record in the database.

    Columns
    -------
    id           : Auto-incrementing primary key.
    name         : Full name (required).
    email        : Unique email address (required).
    age          : Age in years (required).
    course       : Enrolled course / programme (required).
    created_at   : UTC timestamp set automatically on INSERT.
    document_key : S3 object key for an uploaded document (optional).
    """

    __tablename__ = "students"

    id: int = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name: str = Column(String(255), nullable=False)
    email: str = Column(String(255), unique=True, nullable=False, index=True)
    age: int = Column(Integer, nullable=False)
    course: str = Column(String(255), nullable=False)
    created_at: datetime = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    # Optional: set when a document has been uploaded to S3
    document_key: str | None = Column(String(1024), nullable=True, default=None)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Student id={self.id} name={self.name!r} email={self.email!r}>"

