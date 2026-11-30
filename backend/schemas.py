"""
schemas.py – Pydantic v2 request/response models.

Three schema families:
  StudentCreate  – payload for POST /api/students
  StudentUpdate  – payload for PUT  /api/students/{id}
  StudentOut     – response shape (all CRUD endpoints + list)
  StudentList    – paginated list wrapper returned by GET /api/students
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Input schemas
# ---------------------------------------------------------------------------

class StudentCreate(BaseModel):
    """Fields required when creating a new student."""

    name: str = Field(..., min_length=2, max_length=255, examples=["Alice Johnson"])
    email: EmailStr = Field(..., examples=["alice@example.com"])
    age: int = Field(..., ge=1, le=120, examples=[21])
    course: str = Field(..., min_length=2, max_length=255, examples=["Computer Science"])


class StudentUpdate(BaseModel):
    """Fields accepted when updating an existing student.
    All are optional so callers can send only changed fields (PATCH-style),
    but the frontend always sends all four, so PUT semantics are fine too.
    """

    name: str | None = Field(None, min_length=2, max_length=255)
    email: EmailStr | None = None
    age: int | None = Field(None, ge=1, le=120)
    course: str | None = Field(None, min_length=2, max_length=255)


# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------

class StudentOut(BaseModel):
    """Full student record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    age: int
    course: str
    created_at: datetime
    document_key: str | None = None


class StudentList(BaseModel):
    """Wrapper for the list-students response.

    Matches what script.js expects:
        data.total      – total rows in the DB (ignores search filter)
        data.students   – filtered slice
    """

    total: int
    students: list[StudentOut]

