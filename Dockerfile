FROM python:3.14-alphine

WORKDIR /app

# 1. Install dependencies first
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --upgrade pip "setuptools>=83.0.0" \
    && rm -rf /usr/local/lib/python*/site-packages/setuptools-70.3.0* \
    && find / -name "*setuptools-70.3.0*" -exec rm -rf {} + 2>/dev/null || true

# 2. Copy application code
COPY . .

# 3. Create non-root user and switch to it
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:create_app()"]