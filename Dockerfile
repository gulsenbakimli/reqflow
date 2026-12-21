FROM python:3.14-alpine

WORKDIR /app

# 1. Patch Alpine OS packages (fixes busybox, busybox-binsh, ssl_client, sqlite-libs)
RUN apk upgrade --no-cache

# 2. Install Python dependencies, upgrade setuptools, and wipe any bundled 70.3.0 files
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --upgrade pip "setuptools>=83.0.0" \
    && rm -rf /usr/local/lib/python*/ensurepip/_bundled/setuptools* \
    && rm -rf /usr/local/lib/python*/site-packages/setuptools-70.3.0* \
    && find / -iname "*setuptools*70.3.0*" -exec rm -rf {} + 2>/dev/null || true

# 3. Copy application code
COPY . .

# 4. Create non-root user (Alpine syntax) and switch to it
RUN adduser -D -s /bin/sh appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:create_app()"]