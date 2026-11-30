"""
main.py – FastAPI application entry point.

Endpoints
---------
  GET  /health                        – liveness probe (always 200)
  GET  /ready                         – readiness probe (checks DB)
  POST /api/students                  – create student
  GET  /api/students                  – list / search students
  GET  /api/students/{id}             – get one student
  PUT  /api/students/{id}             – update student
  DELETE /api/students/{id}           – delete student
  POST /api/students/{id}/upload      – upload document to S3 (optional)
  GET  /api/students/{id}/document-url – presigned S3 URL (optional)

The FastAPI app also serves the static frontend via StaticFiles mounted at "/".
"""

import logging
import os
from pathlib import Path

import boto3
import botocore.exceptions
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from database import db_is_alive, get_db, init_db
from models import Student
from schemas import StudentCreate, StudentList, StudentOut, StudentUpdate

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Student CRUD API",
    description=(
        "Simple Student Management REST API built with FastAPI and SQLite. "
        "Designed for AWS demo deployments (EC2, ECR, EKS)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# Startup: create tables
# ---------------------------------------------------------------------------

@app.on_event("startup")
def on_startup() -> None:
    logger.info("Initialising database …")
    init_db()
    logger.info("Database ready.")


# ---------------------------------------------------------------------------
# Health / readiness probes
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"], summary="Liveness probe")
def health() -> dict:
    """Always returns 200 OK. Used by Docker/K8s liveness probes."""
    return {"status": "ok"}


@app.get("/ready", tags=["Health"], summary="Readiness probe")
def ready() -> dict:
    """Returns 200 when the database is reachable, 503 otherwise."""
    if db_is_alive():
        return {"status": "ready"}
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Database is not reachable.",
    )


# ---------------------------------------------------------------------------
# CRUD – Students
# ---------------------------------------------------------------------------

@app.post(
    "/api/students",
    response_model=StudentOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Students"],
    summary="Create a student",
)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)) -> Student:
    """Add a new student record to the database."""

    # Check for duplicate email
    existing = db.query(Student).filter(Student.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A student with email '{payload.email}' already exists.",
        )

    student = Student(
        name=payload.name,
        email=payload.email,
        age=payload.age,
        course=payload.course,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    logger.info("Created student id=%s email=%s", student.id, student.email)
    return student


@app.get(
    "/api/students",
    response_model=StudentList,
    tags=["Students"],
    summary="List / search students",
)
def list_students(search: str = "", db: Session = Depends(get_db)) -> dict:
    """
    Return all students.

    Optional query parameter `?search=<term>` filters by name **or** email
    (case-insensitive substring match).

    Response
    --------
    ```json
    {
      "total": 42,       // total rows in DB (ignoring search)
      "students": [...]  // filtered results
    }
    ```
    """
    total: int = db.query(func.count(Student.id)).scalar() or 0

    query = db.query(Student)
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Student.name.ilike(term),
                Student.email.ilike(term),
            )
        )

    students = query.order_by(Student.id).all()
    return {"total": total, "students": students}


@app.get(
    "/api/students/{student_id}",
    response_model=StudentOut,
    tags=["Students"],
    summary="Get one student",
)
def get_student(student_id: int, db: Session = Depends(get_db)) -> Student:
    """Fetch a single student by ID."""
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student {student_id} not found.",
        )
    return student


@app.put(
    "/api/students/{student_id}",
    response_model=StudentOut,
    tags=["Students"],
    summary="Update a student",
)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
) -> Student:
    """Update one or more fields of an existing student."""
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student {student_id} not found.",
        )

    # If the caller changed the email, make sure no other student owns it
    if payload.email and payload.email != student.email:
        conflict = (
            db.query(Student)
            .filter(Student.email == payload.email, Student.id != student_id)
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{payload.email}' is already in use.",
            )

    # Apply only the fields that were actually sent (non-None)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(student, field, value)

    db.commit()
    db.refresh(student)
    logger.info("Updated student id=%s", student.id)
    return student


@app.delete(
    "/api/students/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Students"],
    summary="Delete a student",
)
def delete_student(student_id: int, db: Session = Depends(get_db)) -> None:
    """Permanently remove a student record."""
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student {student_id} not found.",
        )
    db.delete(student)
    db.commit()
    logger.info("Deleted student id=%s", student_id)


# ---------------------------------------------------------------------------
# S3 – optional document upload
# ---------------------------------------------------------------------------

STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local").lower()
AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
AWS_S3_BUCKET: str = os.getenv("AWS_S3_BUCKET", "")


def _require_s3() -> "boto3.client":
    """Return a boto3 S3 client, or raise 501 if S3 is not configured."""
    if STORAGE_BACKEND != "s3" or not AWS_S3_BUCKET:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=(
                "S3 storage is not configured. "
                "Set STORAGE_BACKEND=s3 and AWS_S3_BUCKET in your environment."
            ),
        )
    return boto3.client("s3", region_name=AWS_REGION)


@app.post(
    "/api/students/{student_id}/upload",
    tags=["Documents"],
    summary="Upload a document to S3",
)
def upload_document(
    student_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    """
    Upload a document file to S3 and store the S3 key on the student record.

    Requires STORAGE_BACKEND=s3 and AWS_S3_BUCKET to be set.
    The EC2/EKS instance must have an IAM role with `s3:PutObject` permission.
    """
    s3 = _require_s3()

    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student {student_id} not found.",
        )

    # Build a unique key: students/<id>/<original_filename>
    safe_name = Path(file.filename or "document").name
    key = f"students/{student_id}/{safe_name}"

    try:
        s3.upload_fileobj(
            file.file,
            AWS_S3_BUCKET,
            key,
            ExtraArgs={"ContentType": file.content_type or "application/octet-stream"},
        )
    except botocore.exceptions.BotoCoreError as exc:
        logger.error("S3 upload failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"S3 upload failed: {exc}",
        ) from exc

    # Persist the key on the student record
    student.document_key = key
    db.commit()
    db.refresh(student)
    logger.info("Uploaded document for student id=%s key=%s", student_id, key)
    return {"document_key": key}


@app.get(
    "/api/students/{student_id}/document-url",
    tags=["Documents"],
    summary="Get a presigned S3 URL for the student's document",
)
def document_url(student_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Generate a short-lived (1 hour) presigned GET URL for the student's document.

    Requires STORAGE_BACKEND=s3 and AWS_S3_BUCKET to be set.
    """
    s3 = _require_s3()

    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student {student_id} not found.",
        )
    if not student.document_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No document has been uploaded for this student.",
        )

    try:
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": AWS_S3_BUCKET, "Key": student.document_key},
            ExpiresIn=3600,
        )
    except botocore.exceptions.BotoCoreError as exc:
        logger.error("Failed to generate presigned URL: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not generate presigned URL: {exc}",
        ) from exc

    return {"url": url, "document_key": student.document_key}


# ---------------------------------------------------------------------------
# Static frontend – mount LAST so API routes take priority
# ---------------------------------------------------------------------------

# Resolve the path to the frontend directory relative to this file.
# In Docker the layout is: /app/backend/main.py  /app/frontend/
_FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

if _FRONTEND_DIR.exists():
    app.mount(
        "/",
        StaticFiles(directory=str(_FRONTEND_DIR), html=True),
        name="frontend",
    )
    logger.info("Serving frontend from %s", _FRONTEND_DIR)
else:
    logger.warning(
        "Frontend directory not found at %s – static UI will not be served.",
        _FRONTEND_DIR,
    )

