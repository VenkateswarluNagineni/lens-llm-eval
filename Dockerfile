# Eval-service image. Runner (Anthropic/open-model) extras are layered in later phases.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir -e ".[serve]"

# The `lens` CLI is the default entrypoint; the FastAPI service lands in phase 9.
ENTRYPOINT ["lens"]
CMD ["--help"]
