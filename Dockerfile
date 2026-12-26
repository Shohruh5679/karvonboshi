FROM node:22-alpine AS assets
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY templates ./templates
COPY apps ./apps
COPY static ./static
RUN npm run build:css

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgdal32 libgeos-c1v5 \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home appuser
COPY requirements ./requirements
RUN pip install --no-cache-dir --require-hashes -r requirements/production.txt
COPY . .
COPY --from=assets /app/static/css/tailwind.css /app/static/css/tailwind.css
RUN python manage.py collectstatic --noinput && mkdir -p /app/media && chown -R appuser:appuser /app
USER appuser
CMD ["gunicorn", "config.asgi:application", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]
