FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY runbooks ./runbooks
RUN pip install .

# non-root; reports/ (postmortems + audit log) is a mounted volume
RUN useradd --create-home agent && mkdir -p /app/reports && chown -R agent /app
USER agent

ENV AIOPS_HOME=/app AIOPS_RUNBOOKS=/app/runbooks AIOPS_REPORTS=/app/reports AIOPS_AUDIT=/app/reports/audit.jsonl
ENTRYPOINT ["aiops-agent"]
CMD ["--scenario", "memory_leak"]
