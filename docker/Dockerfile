# Image for the SubnetHub backend (the "api" container). Phase 3.
# Built by docker compose from the repo root (see docker/docker-compose.yml).
# The image holds the code itself: nothing is mounted from the host at run time.

FROM python:3.12-slim

# Do not write .pyc files, and print logs straight away (no buffering).
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install the packages first. Docker caches this step, so changing our code
# later does not download everything again.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy our own code into the image.
COPY app ./app
COPY scripts ./scripts
COPY docker/start_api.sh ./start_api.sh

# Run as a normal user, not as root.
RUN useradd --create-home subnethub
USER subnethub

# The backend listens on 8000 inside the lab-net network. This port is NOT published.
EXPOSE 8000

CMD ["bash", "start_api.sh"]
