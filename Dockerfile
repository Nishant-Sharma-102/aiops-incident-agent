FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run as a non-root user; output/ and cache/ are meant to be mounted volumes
RUN useradd --create-home appuser && mkdir -p output cache && chown -R appuser /app
USER appuser

ENTRYPOINT ["python", "main.py"]
CMD ["--max-per-niche", "5"]
