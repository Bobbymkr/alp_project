FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    software-properties-common \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ ./src/
COPY api/ ./api/
COPY config.yaml .
COPY main.py .
COPY start_api.py .
COPY frontend/ ./frontend/

# Create non-root user first
RUN useradd --create-home --shell /bin/bash app

# Create data directories with proper ownership
RUN mkdir -p data/{chroma_db,new_books,backups} logs && \
    chown -R app:app /app

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
# ALP_API_KEY must be injected at runtime via -e or docker secrets.
# The application refuses to start if this is not set.

# Expose ports
EXPOSE 8000 3000

# Switch to non-root user
USER app

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["python", "start_api.py"]