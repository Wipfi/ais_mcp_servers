FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace

WORKDIR /workspace

COPY mock_valhalla/requirements.txt /tmp/mock-valhalla-requirements.txt
RUN pip install --no-cache-dir -r /tmp/mock-valhalla-requirements.txt

COPY . /workspace

CMD ["uvicorn", "mock_valhalla.src.mock_valhalla_service:app", "--host", "0.0.0.0", "--port", "8020"]
