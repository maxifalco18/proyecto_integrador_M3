FROM python:3.10-slim

WORKDIR /app

# Install system dependencies if needed (e.g., for lxml or git)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY ingest.py .

# Entrypoint setup
ENTRYPOINT ["python", "ingest.py"]
CMD ["--help"]
