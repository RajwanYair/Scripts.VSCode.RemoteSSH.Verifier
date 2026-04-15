# Multi-stage Dockerfile for VSCode Remote SSH Manager
# Optimized for production deployment

# Stage 1: Base image with dependencies
FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    openssh-client \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements-minimal.txt requirements.txt ./
RUN pip install --no-cache-dir -r requirements-minimal.txt

# Stage 2: Development image
FROM base AS development

# Install development dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-cov \
    pytest-asyncio \
    black \
    flake8 \
    mypy

# Copy application code
COPY . .

# Run as non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expose web GUI port
EXPOSE 8000

# Default command for development
CMD ["python", "vscode-ssh-manager", "--web", "--host", "0.0.0.0", "--port", "8000"]

# Stage 3: Production image
FROM base AS production

# Copy only necessary files
COPY src/ ./src/
COPY config/ ./config/
COPY vscode-ssh-manager ./
COPY LICENSE VERSION ./

# Run as non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Create .ssh directory for user
RUN mkdir -p /home/appuser/.ssh && \
    chmod 700 /home/appuser/.ssh

# Expose web GUI port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Production command
CMD ["python", "vscode-ssh-manager", "--web", "--host", "0.0.0.0", "--port", "8000"]

# Stage 4: Testing image
FROM development AS testing

# Run tests
RUN pytest tests/ -v --cov=src

# Stage 5: CLI-only minimal image
FROM python:3.11-alpine AS cli

# Install minimal dependencies
RUN apk add --no-cache openssh-client

WORKDIR /app

# Copy minimal requirements
COPY requirements-minimal.txt ./
RUN pip install --no-cache-dir -r requirements-minimal.txt

# Copy application
COPY src/ ./src/
COPY config/ ./config/
COPY vscode-ssh-cli vscode-ssh-manager ./
COPY VERSION ./

# Run as non-root
RUN adduser -D -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Create .ssh directory
RUN mkdir -p /home/appuser/.ssh && \
    chmod 700 /home/appuser/.ssh

# CLI entrypoint
ENTRYPOINT ["python", "vscode-ssh-manager", "--cli"]
