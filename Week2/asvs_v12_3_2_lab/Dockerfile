FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl openssl iproute2 && rm -rf /var/lib/apt/lists/*
COPY dist/*.whl /tmp/dist/
RUN pip install --no-cache-dir /tmp/dist/*.whl
WORKDIR /lab
