FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app ./app

# Copy frontend (served by FastAPI via StaticFiles)
COPY frontend ./frontend

# Copy Alembic config and migrations (applied at startup)
COPY alembic.ini ./
COPY migrations ./migrations

# Expose default port (Render injects PORT)
EXPOSE 8000

# Apply migrations, then start uvicorn (port from $PORT on Render)
CMD sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"
