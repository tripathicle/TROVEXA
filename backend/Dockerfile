FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home --shell /usr/sbin/nologin app

COPY pyproject.toml ./
COPY app ./app
COPY alembic.ini ./
COPY alembic ./alembic
# The security-lab file fixture endpoint resolves names under this directory.
COPY tests/fixtures/lab_files ./tests/fixtures/lab_files

RUN pip install --no-cache-dir .

USER app

EXPOSE 8000

# One replica per environment; a scaled-out deployment should run migrations as a
# separate job so replicas do not race on startup.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
