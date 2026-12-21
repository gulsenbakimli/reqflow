FROM python:3.13-alpine

WORKDIR /app

# 1. Patch Alpine OS packages
RUN apk upgrade --no-cache

# 2. Install ONLY runtime dependencies (skip pytest, bandit, pip-audit in production)
RUN pip install --no-cache-dir \
    Flask==3.1.3 \
    Flask-SQLAlchemy==3.1.1 \
    gunicorn==23.0.0 \
    "psycopg[binary]" \
    "setuptools>=83.0.0"

# 3. Copy application code
COPY . .

# 4. Create non-root user (Alpine syntax) and switch to it
RUN adduser -D -s /bin/sh appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:create_app()"]