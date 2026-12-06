FROM python:3.11-slim AS base

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY static/ static/
COPY tests/ tests/
COPY pyproject.toml .
COPY sample_data/ sample_data/

RUN python -m pytest tests/ -v --tb=short

EXPOSE 8000

ENTRYPOINT ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
