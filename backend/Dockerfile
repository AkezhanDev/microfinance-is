FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# postgresql-client gives us pg_dump, so "manage.py backup" can make an SQL copy too.
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# A random SECRET_KEY for this image only (local Docker). It is made here, so no key is in git.
# A SECRET_KEY environment value (Render, a real server) always wins over this file.
RUN python -c "import secrets; print(secrets.token_urlsafe(50))" > /app/.secret_key && chmod 600 /app/.secret_key
ENV SECRET_KEY_FILE=/app/.secret_key

# Static files (Django admin, Swagger) are collected once, when the image is built.
# WhiteNoise serves them. No database is needed for this step.
RUN python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["sh", "docker/entrypoint.sh"]
