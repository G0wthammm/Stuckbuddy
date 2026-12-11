# One image serves both the API and the built dashboard.

# 1. Build the React dashboard
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. Python API, serving the dashboard from /app/static
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STUCKBUDDY_STATIC_DIR=/app/static \
    STUCKBUDDY_DATA_DIR=/tmp/stuckbuddy
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist ./static
EXPOSE 8000
# Render and most hosts pass the port in $PORT.
CMD ["sh", "-c", "uvicorn stuckbuddy.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
