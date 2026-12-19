
FROM python:3.12-slim

# Prevent Python from writing bytecode and buffering logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/cache/huggingface

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    pkg-config \
    graphviz \
    libgraphviz-dev \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Configure uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy

# Copy dependency configuration
COPY pyproject.toml uv.lock ./

# Install Python dependencies
RUN uv sync --frozen --no-dev --no-install-project

# Install the spaCy model required by Presidio
RUN uv run python -m spacy download en_core_web_lg

# Copy application source
COPY Assignment/ ./Assignment/

# Create cache directory
RUN mkdir -p /cache/huggingface

EXPOSE 7860 8000

CMD ["uv", "run", "python", "assignment/app.py"]
