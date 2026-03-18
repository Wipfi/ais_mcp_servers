FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY agent/requirements.txt /tmp/agent-requirements.txt
RUN pip install --no-cache-dir -r /tmp/agent-requirements.txt

COPY . /workspace
RUN chmod +x /workspace/agent/entrypoint.sh

ENTRYPOINT ["/workspace/agent/entrypoint.sh"]
CMD ["python", "-m", "agent.src.main", "demo", "--scenario", "all"]
