"""
tests/test_students.py – Pytest suite for the Student CRUD API.

Each test class is fully isolated: it spins up a fresh in-memory SQLite
database so tests never interfere with each other or with any real data.

Run from the backend/ directory:
    pytest tests/ -v
    pytest tests/ -v --tb=short

Expected: 25 tests passing.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# ---------------------------------------------------------------------------
# Override the database before importing the app
# ---------------------------------------------------------------------------

# StaticPool ensures all connections share the same in-memory SQLite database.
TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)

# Create tables once for the whole test session
from models import Base  # noqa: E402  (import after engine is set)
Base.metadata.create_all(bind=test_engine)

# Patch the app's engine & get_db dependency
import database  # noqa: E402
from database import get_db  # noqa: E402
from main import app  # noqa: E402

database.engine = test_engine


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clean_db():
    """Wipe all rows before every test to guarantee isolation."""
    from models import Student
    db = TestSessionLocal()
    db.query(Student).delete()
    db.commit()
    db.close()
    yield


def _create(payload: dict) -> dict:
    """Helper: POST a student and return the JSON response."""
    r = client.post("/api/students", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


ALICE = {"name": "Alice Johnson", "email": "alice@example.com", "age": 21, "course": "Computer Science"}
BOB   = {"name": "Bob Smith",     "email": "bob@example.com",   "age": 23, "course": "Data Science"}
CAROL = {"name": "Carol White",   "email": "carol@example.com", "age": 20, "course": "Mathematics"}


# ---------------------------------------------------------------------------
# Health endpoints
# ---------------------------------------------------------------------------

class TestHealth:
    def test_liveness(self):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}

    def test_readiness(self):
        r = client.get("/ready")
        assert r.status_code == 200
        assert r.json()["status"] == "ready"


# ---------------------------------------------------------------------------
# Create student  (POST /api/students)
# ---------------------------------------------------------------------------

class TestCreateStudent:
    def test_create_success(self):
        r = client.post("/api/students", json=ALICE)
        assert r.status_code == 201
        body = r.json()
        assert body["name"]   == ALICE["name"]
        assert body["email"]  == ALICE["email"]
        assert body["age"]    == ALICE["age"]
        assert body["course"] == ALICE["course"]
        assert "id" in body
        assert "created_at" in body

    def test_create_duplicate_email(self):
        _create(ALICE)
        r = client.post("/api/students", json=ALICE)
        assert r.status_code == 409

    def test_create_missing_name(self):
        payload = {**ALICE}
        del payload["name"]
        r = client.post("/api/students", json=payload)
        assert r.status_code == 422

    def test_create_invalid_email(self):
        payload = {**ALICE, "email": "not-an-email"}
        r = client.post("/api/students", json=payload)
        assert r.status_code == 422

    def test_create_age_out_of_range(self):
        r = client.post("/api/students", json={**ALICE, "age": 0})
        assert r.status_code == 422
        r2 = client.post("/api/students", json={**ALICE, "age": 121})
        assert r2.status_code == 422

    def test_create_name_too_short(self):
        r = client.post("/api/students", json={**ALICE, "name": "A"})
        assert r.status_code == 422


# ---------------------------------------------------------------------------
# List students  (GET /api/students)
# ---------------------------------------------------------------------------

class TestListStudents:
    def test_list_empty(self):
        r = client.get("/api/students")
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 0
        assert body["students"] == []

    def test_list_multiple(self):
        _create(ALICE)
        _create(BOB)
        r = client.get("/api/students")
        body = r.json()
        assert body["total"] == 2
        assert len(body["students"]) == 2

    def test_search_by_name(self):
        _create(ALICE)
        _create(BOB)
        r = client.get("/api/students?search=alice")
        body = r.json()
        # total reflects all rows, not search results
        assert body["total"] == 2
        assert len(body["students"]) == 1
        assert body["students"][0]["email"] == ALICE["email"]

    def test_search_by_email(self):
        _create(ALICE)
        _create(BOB)
        r = client.get("/api/students?search=bob@")
        body = r.json()
        assert len(body["students"]) == 1
        assert body["students"][0]["name"] == BOB["name"]

    def test_search_no_match(self):
        _create(ALICE)
        r = client.get("/api/students?search=zzznomatch")
        body = r.json()
        assert len(body["students"]) == 0
        assert body["total"] == 1   # total still counts all rows


# ---------------------------------------------------------------------------
# Get one student  (GET /api/students/{id})
# ---------------------------------------------------------------------------

class TestGetStudent:
    def test_get_existing(self):
        created = _create(ALICE)
        r = client.get(f"/api/students/{created['id']}")
        assert r.status_code == 200
        assert r.json()["email"] == ALICE["email"]

    def test_get_not_found(self):
        r = client.get("/api/students/99999")
        assert r.status_code == 404

    def test_get_returns_document_key_null_by_default(self):
        created = _create(ALICE)
        r = client.get(f"/api/students/{created['id']}")
        assert r.json()["document_key"] is None


# ---------------------------------------------------------------------------
# Update student  (PUT /api/students/{id})
# ---------------------------------------------------------------------------

class TestUpdateStudent:
    def test_update_name(self):
        created = _create(ALICE)
        r = client.put(f"/api/students/{created['id']}", json={**ALICE, "name": "Alicia"})
        assert r.status_code == 200
        assert r.json()["name"] == "Alicia"

    def test_update_email(self):
        created = _create(ALICE)
        r = client.put(
            f"/api/students/{created['id']}",
            json={**ALICE, "email": "newalice@example.com"},
        )
        assert r.status_code == 200
        assert r.json()["email"] == "newalice@example.com"

    def test_update_email_conflict(self):
        a = _create(ALICE)
        _create(BOB)
        # Try to give Alice's record Bob's email
        r = client.put(f"/api/students/{a['id']}", json={**ALICE, "email": BOB["email"]})
        assert r.status_code == 409

    def test_update_not_found(self):
        r = client.put("/api/students/99999", json=ALICE)
        assert r.status_code == 404

    def test_update_invalid_age(self):
        created = _create(ALICE)
        r = client.put(f"/api/students/{created['id']}", json={**ALICE, "age": -5})
        assert r.status_code == 422


# ---------------------------------------------------------------------------
# Delete student  (DELETE /api/students/{id})
# ---------------------------------------------------------------------------

class TestDeleteStudent:
    def test_delete_success(self):
        created = _create(ALICE)
        r = client.delete(f"/api/students/{created['id']}")
        assert r.status_code == 204

    def test_delete_removes_record(self):
        created = _create(ALICE)
        client.delete(f"/api/students/{created['id']}")
        r = client.get(f"/api/students/{created['id']}")
        assert r.status_code == 404

    def test_delete_not_found(self):
        r = client.delete("/api/students/99999")
        assert r.status_code == 404

    def test_total_decrements_after_delete(self):
        a = _create(ALICE)
        _create(BOB)
        client.delete(f"/api/students/{a['id']}")
        r = client.get("/api/students")
        assert r.json()["total"] == 1


# ---------------------------------------------------------------------------
# S3 endpoints – local mode returns 501
# ---------------------------------------------------------------------------

class TestS3NotConfigured:
    def test_upload_returns_501_in_local_mode(self):
        created = _create(ALICE)
        r = client.post(
            f"/api/students/{created['id']}/upload",
            files={"file": ("test.pdf", b"dummy content", "application/pdf")},
        )
        assert r.status_code == 501

    def test_document_url_returns_501_in_local_mode(self):
        created = _create(ALICE)
        r = client.get(f"/api/students/{created['id']}/document-url")
        assert r.status_code == 501

