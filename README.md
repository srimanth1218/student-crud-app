# 🎓 Student CRUD Application

A simple, clean Student Management web application built with **FastAPI** and **SQLite**, designed to demonstrate CRUD operations and AWS deployment patterns.

> **Purpose:** This project is an educational demonstration of cloud computing concepts including EC2, S3, Docker, ECR, Kubernetes, and EKS.

---

## ✨ Features

- ✅ **Create** – Add new student records with form validation
- ✅ **Read** – View all students in a sortable table
- ✅ **Update** – Edit student information inline
- ✅ **Delete** – Remove records with a confirmation dialog
- ✅ **Search** – Filter students by name or email (live search)
- ✅ **Persistent storage** – SQLite database survives container restarts
- ✅ **REST API** – FastAPI with automatic Swagger docs
- ✅ **Docker ready** – Single-command startup with Docker Compose
- ✅ **AWS ready** – Manifests and scripts for EC2, ECR, and EKS
- ✅ **Optional S3** – Document upload extension

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Backend | Python 3.11+, FastAPI, Uvicorn |
| Validation | Pydantic v2 |
| Database ORM | SQLAlchemy 2.x |
| Database | SQLite (dev) / PostgreSQL (prod-optional) |
| File Storage | AWS S3 + Boto3 (optional) |
| Container | Docker, Docker Compose |
| Cloud | AWS EC2, ECR, EKS |
| Orchestration | Kubernetes |
| Testing | Pytest, FastAPI TestClient |

---

## 📁 Folder Structure

```
student-crud-app/
│
├── frontend/               # Static web UI (served by FastAPI)
│   ├── index.html          # Application shell
│   ├── style.css           # Styles (CSS variables, responsive)
│   ├── script.js           # All frontend logic (fetch, DOM, validation)
│   └── config.js           # API base URL configuration
│
├── backend/                # FastAPI application
│   ├── main.py             # API routes + app entry point
│   ├── database.py         # DB connection, session, health check
│   ├── models.py           # SQLAlchemy Student model
│   ├── schemas.py          # Pydantic request/response schemas
│   ├── requirements.txt    # Python dependencies
│   └── tests/
│       ├── __init__.py
│       └── test_students.py  # Pytest test suite (25+ tests)
│
├── infrastructure/
│   ├── ec2/
│   │   ├── user-data.sh    # EC2 bootstrap script (Docker install)
│   │   └── README.md       # EC2 deployment guide
│   ├── s3/
│   │   └── README.md       # S3 concepts and setup guide
│   ├── ecr/
│   │   └── README.md       # ECR push/pull guide
│   └── eks/
│       ├── namespace.yaml  # K8s namespace
│       ├── deployment.yaml # K8s deployment + PVC
│       ├── service.yaml    # K8s LoadBalancer service
│       └── README.md       # EKS deployment guide
│
├── Dockerfile              # Single-image build (backend + frontend)
├── docker-compose.yml      # Local Docker stack
├── .dockerignore           # Docker build exclusions
├── .gitignore              # Git exclusions
├── .env.example            # Environment variable template
├── README.md               # This file
└── DEPLOYMENT_GUIDE.md     # Complete deployment walkthrough
```

---

## 🏗️ Application Architecture

```mermaid
graph TD
    Browser["🌐 Browser\n(HTML + CSS + JS)"]
    FastAPI["⚡ FastAPI Backend\n(Python 3.11)"]
    SQLite["🗄️ SQLite Database\n(persistent file)"]
    S3["☁️ AWS S3\n(optional documents)"]

    Browser -->|"HTTP fetch()"| FastAPI
    FastAPI -->|"SQLAlchemy ORM"| SQLite
    FastAPI -->|"boto3 (optional)"| S3
    FastAPI -->|"StaticFiles"| Browser
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Liveness probe |
| `GET` | `/ready` | Readiness probe (checks DB) |
| `POST` | `/api/students` | Create a student |
| `GET` | `/api/students` | List all students (supports `?search=`) |
| `GET` | `/api/students/{id}` | Get one student |
| `PUT` | `/api/students/{id}` | Update a student |
| `DELETE` | `/api/students/{id}` | Delete a student |
| `POST` | `/api/students/{id}/upload` | Upload document to S3 (optional) |
| `GET` | `/api/students/{id}/document-url` | Get presigned S3 URL (optional) |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc API docs |

---

## ⚙️ Prerequisites

- Python 3.11+ (for local development without Docker)
- pip
- Docker Desktop (for Docker deployment)
- AWS CLI (for cloud deployment)

---

## 🚀 Local Setup (Without Docker)

```bash
# 1. Navigate to the project
cd student-crud-app

# 2. Create a virtual environment
python -m venv venv

# Activate – Windows:
venv\Scripts\activate
# Activate – macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r backend/requirements.txt

# 4. Create the data directory
mkdir data

# 5. Start the backend
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The application is now available at: **http://localhost:8000**

Swagger docs: **http://localhost:8000/docs**

---

## 🐳 Docker Setup

```bash
# Build and start
docker compose up --build

# Start in background
docker compose up -d --build

# View logs
docker compose logs -f

# Stop (keep data)
docker compose down

# Stop and delete data
docker compose down -v

# Check status
docker compose ps
```

Application: **http://localhost:8000**

---

## 🧪 Running Tests

```bash
# Navigate to backend directory
cd backend

# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --tb=short

# Run a specific test class
pytest tests/test_students.py::TestCreateStudent -v
```

Expected output: **25 tests passing**.

---

## 🔧 Environment Variables

Copy `.env.example` to `.env` and edit as needed:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./data/students.db` | Database connection string |
| `STORAGE_BACKEND` | `local` | `local` or `s3` |
| `AWS_REGION` | `us-east-1` | AWS region for S3 |
| `AWS_S3_BUCKET` | _(empty)_ | S3 bucket name |

---

## 🩺 Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 8000 already in use | `lsof -i :8000` then kill the process |
| Database not found | Ensure `data/` directory exists; check `DATABASE_URL` |
| CORS errors in browser | Backend is not running; check `uvicorn` output |
| `ModuleNotFoundError` | Activate venv and run `pip install -r requirements.txt` |
| Docker: bind mount permission | Ensure `data/` directory exists before `docker compose up` |
| Tests fail with import error | Run pytest from the `backend/` directory |

---

## 📚 Documentation

- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) – Complete AWS deployment walkthrough
- [infrastructure/ec2/README.md](infrastructure/ec2/README.md) – EC2 guide
- [infrastructure/s3/README.md](infrastructure/s3/README.md) – S3 guide
- [infrastructure/ecr/README.md](infrastructure/ecr/README.md) – ECR guide
- [infrastructure/eks/README.md](infrastructure/eks/README.md) – EKS & Kubernetes guide
