# --- Stage 1: Build dependencies ---
FROM python:3.13-alpine AS builder

WORKDIR /build

RUN pip install --no-cache-dir --prefix=/install \
    Flask==3.1.3 \
    Flask-SQLAlchemy==3.1.1 \
    gunicorn==23.0.0 \
    "psycopg[binary]"

# --- Stage 2: Clean runtime image ---
FROM python:3.13-alpine

WORKDIR /app

# 1. Patch Alpine OS packages
RUN apk upgrade --no-cache

# 2. Remove bundled pip, setuptools, ensurepip, and vendored msgpack/urllib3 from base image
RUN rm -rf \
    /usr/local/lib/python3.13/site-packages/pip* \
    /usr/local/lib/python3.13/site-packages/setuptools* \
    /usr/local/lib/python3.13/site-packages/wheel* \
    /usr/local/lib/python3.13/ensurepip \
    /usr/local/bin/pip*

# 3. Copy only the installed runtime packages from builder
COPY --from=builder /install /usr/local

# 4. Copy application code
COPY . .

# 5. Create non-root user and switch to it
RUN adduser -D -s /bin/sh appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:create_app()"]