# ReqFlow

ReqFlow is a Flask-based requirements and test traceability web application with role-based permissions (`Manager`, `BA`, `QA`), SQLAlchemy ORM, and PostgreSQL support for containerized deployment.

## Local Setup & Commands (Before VibeHub)

### 1. Create and activate a virtual environment (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables (optional for local SQLite)
By default, the app uses a local SQLite database (`sqlite:///reqflow.db`) when `DATABASE_URL` is not set.
```powershell
$env:SECRET_KEY = "dev-only-change-me"
$env:MAX_UPLOAD_MB = "5"
$env:AI_ENABLED = "false"
```

### 4. Run syntax check and tests
```powershell
python -m py_compile app/routes.py app/health.py app/models.py app/__init__.py
pytest
```

### 5. Run the application locally
```powershell
flask run
```
Or with Gunicorn (matching the container runtime):
```powershell
gunicorn -b 0.0.0.0:8000 "app:create_app()"
```

### 6. Commit and push to GitHub (before deploying on VibeHub)
```powershell
git add .
git commit -m "Initial ReqFlow setup"
git push
```

## Health Check Endpoints
* **Liveness:** `/health` or `/health/live` (returns `200 OK` without querying the database)
* **Readiness:** `/health/ready` (executes `SELECT 1` to verify database connectivity)

## Deployment Notes (VibeHub)
* Set the **Liveness probe path** in VibeHub to `/health/live` on port `8000`.
* Set the **Readiness probe path** in VibeHub to `/health/ready` once `DATABASE_URL` is configured with `postgresql+psycopg://`.
