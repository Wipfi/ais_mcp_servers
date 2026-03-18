FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace

WORKDIR /workspace

COPY mock_nav_backend/requirements.txt /tmp/mock-nav-requirements.txt
RUN pip install --no-cache-dir -r /tmp/mock-nav-requirements.txt

COPY . /workspace

CMD ["uvicorn", "mock_nav_backend.src.mock_nav_service:app", "--host", "0.0.0.0", "--port", "8010"]
