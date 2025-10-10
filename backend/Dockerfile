# syntax=docker/dockerfile:1

# -------------------------------
# Base Python environment
# -------------------------------
ARG PYTHON_VERSION=3.12
FROM python:${PYTHON_VERSION}-slim as base

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.9.1 /uv /uvx /bin/

# Environment setup
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# -------------------------------
# Create a non-root user
# -------------------------------
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/home/appuser" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

# -------------------------------
# Install dependencies (as root)
# -------------------------------
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --no-install-project --frozen

# -------------------------------
# Copy source code
# -------------------------------
COPY . .

# Fix permissions (only on relevant dirs)
RUN chown -R appuser:appuser /app /home/appuser

# -------------------------------
# Switch to non-root user
# -------------------------------
USER appuser

# -------------------------------
# Runtime config
# -------------------------------
EXPOSE 8000

# Run the FastAPI app via uv
CMD ["uv", "run", "fastapi", "run", "main.py", "--host", "0.0.0.0", "--port", "8000"]
