FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pipeline/ pipeline/
COPY tests/ tests/
COPY dashboard/ dashboard/

# The raw files are not in the image. Mount them when you run it:
#   docker run --rm -v "$(pwd)/data:/app/data" -v "$(pwd)/logs:/app/logs" civicpulse
CMD ["python", "-m", "pipeline.run"]
