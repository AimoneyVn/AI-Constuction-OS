FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OS_HOST=0.0.0.0 \
    OS_DB=/data/site.db

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 construction \
    && useradd --uid 10001 --gid construction --no-create-home construction \
    && install -d -m 0700 -o construction -g construction /data

WORKDIR /app
COPY requirements-phase1.txt ./
RUN --mount=type=secret,id=pip_ca,target=/run/secrets/pip_ca \
    if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi \
    && python -m pip install --no-cache-dir -r requirements-phase1.txt
COPY src/ ./src/
COPY frontend/ ./frontend/
COPY database/ ./database/
RUN chmod -R a+rX /app/src /app/frontend /app/database

USER 10001:10001
EXPOSE 8765
CMD ["python", "-m", "src.server"]
