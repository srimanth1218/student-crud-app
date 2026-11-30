# ============================================================
# Dockerfile – Student CRUD Application
# ============================================================
# Single image: FastAPI backend serves the static frontend.
# Runs on port 8000 inside the container.
# ============================================================

FROM python:3.11-slim

# ---- Labels ------------------------------------------------
LABEL maintainer="student-crud-app"
LABEL description="Simple Student CRUD Application – FastAPI + SQLite"

# ---- System setup ------------------------------------------
# Create a non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# ---- Install Python dependencies ---------------------------
# Copy requirements first so Docker can cache this layer
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# ---- Copy application source --------------------------------
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# ---- Create data directory for SQLite ----------------------
# This is the mount point for the persistent volume
RUN mkdir -p /app/data && chown -R appuser:appuser /app/data

# ---- Switch to non-root user --------------------------------
USER appuser

# ---- Environment defaults ----------------------------------
ENV DATABASE_URL=sqlite:////app/data/students.db
ENV STORAGE_BACKEND=local
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# ---- Expose port -------------------------------------------
EXPOSE 8000

# ---- Health check ------------------------------------------
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# ---- Start application --------------------------------------
# Working directory is /app; main.py is in /app/backend/
WORKDIR /app/backend
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
