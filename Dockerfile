# Hardened guard-base/python-3.13 (ADR-0313): Amazon Linux 2023, non-root user 1000, Python and pip in /opt/venv.
FROM 705909755305.dkr.ecr.us-east-1.amazonaws.com/guard-base/python-3.13@sha256:63a8f63e4aca283016c3cdaa49d5089b90e894d241cc7cab3a6beee9ce9fe448

WORKDIR /app

# Install dependencies (one pip install)
COPY pyproject.toml ./
RUN pip install --no-cache-dir . && pip check

# Copy application code
COPY app/ ./app/

# pip check passes on an empty environment; a real import proves the venv is populated.
RUN python -c "import fastapi, uvicorn, boto3, authzed, jose"

USER 1000

# Expose port
EXPOSE 8090

# Run with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8090", "--workers", "2"]
