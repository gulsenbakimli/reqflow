FROM python:3.14-slim

WORKDIR /app

# 1. Install dependencies first for Docker layer caching
# 1. Upgrade setuptools to fix CVEs, then install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade "setuptools>=83.0.0" \
    && pip install --no-cache-dir -r requirements.txt
# 2. Copy application code
COPY . .

# 3. Create non-root user and switch to it
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:create_app()"]