#!/bin/bash
# Start-up command of the api container.
# 1. Create the tables (does nothing if they already exist).
# 2. Start gunicorn with 2 uvicorn workers on port 8000.

set -e

python -m scripts.setup_db tables

# 0.0.0.0 inside the container means "every interface of this container",
# which is only its lab-net address. The port is not published to the Docker VM.
# --forwarded-allow-ips: trust X-Forwarded-* headers only from the web container.
exec gunicorn app.main:app \
    --worker-class uvicorn_worker.UvicornWorker \
    --workers 2 \
    --bind 0.0.0.0:8000 \
    --forwarded-allow-ips="$WEB_CONTAINER_IP"
