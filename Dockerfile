FROM python:3.13-alpine

WORKDIR /app

# 1. Patch Alpine OS packages
RUN apk upgrade --no-cache

# 2. Install Python dependencies and ensure patched setuptools
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --upgrade pip "setuptools>=83.0.0"

# 3. Copy application code
COPY . .

# 4. Create non-root user (Alpine syntax) and switch to it
RUN adduser -D -s /bin/sh appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:create_app()"]