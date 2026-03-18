FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace

WORKDIR /workspace

COPY mcp_bridge/requirements.txt /tmp/mcp-bridge-requirements.txt
RUN pip install --no-cache-dir -r /tmp/mcp-bridge-requirements.txt

COPY . /workspace

CMD ["uvicorn", "mcp_bridge.src.server:app", "--host", "0.0.0.0", "--port", "8000"]
