# JejakAnomali — slim, non-root, read-only-friendly
FROM python:3.12-slim

# no apt packages needed; create an unprivileged user
RUN useradd --create-home --shell /usr/sbin/nologin ja

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY frontend/ frontend/

USER ja
ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=8000 DOCS_ENABLED=false

# read-only filesystem compatible: nothing is written at runtime
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')" || exit 1

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
