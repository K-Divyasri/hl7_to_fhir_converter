# Dockerfile for the h2f FastAPI service.
#
# HOW TO USE THIS FILE: it is written to be BUILT FROM INSIDE build_from_scratch/, the
# same way github_actions/tests.yml is written to be copied into .github/workflows/.
# Copy it there before building:
#
#   copy hosting\Dockerfile build_from_scratch\Dockerfile      (PowerShell)
#   cd build_from_scratch
#   docker build -t h2f-api .
#   docker run -p 8000:8000 h2f-api
#
# Why copy it in rather than point Docker at a parent folder: Docker's build context is
# whatever directory you build FROM, and this file only needs requirements.txt, the h2f/
# package, and serve.py - all three already live in build_from_scratch/. Building from
# there keeps the COPY paths below one level deep and matches exactly what Render/
# Railway/Fly.io/HF Spaces do when you tell them "root directory: build_from_scratch".
#
# You need this file only for the Docker-based deploy targets (Hugging Face Spaces'
# Docker SDK, Railway, Fly.io). Render's own web service does NOT need it - Render
# builds straight from requirements.txt with its own buildpack (see render.yaml).

FROM python:3.12-slim

WORKDIR /app

# --- dependencies first: this layer only rebuilds when requirements.txt changes, not
#     every time you edit h2f/ code - keeps rebuilds fast. ---
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- now the actual code ---
COPY h2f/ h2f/
COPY serve.py .

# Run as a non-root user. Nothing here needs root - it's a stateless, read-only
# conversion service with no database and no writes to disk - so there is no reason to
# run the process as root inside the container.
RUN useradd --create-home --shell /bin/bash appuser
USER appuser

# Most hosts (Render, Railway, Fly.io, HF Spaces) inject their own $PORT and expect the
# process to bind to it. Default to 8000 for a plain `docker run` with no $PORT set, but
# honor $PORT if the platform provides one.
ENV PORT=8000
EXPOSE 8000

# Shell form so $PORT expands. --host 0.0.0.0 is required inside a container - binding
# to 127.0.0.1 (serve.py's default) would make the service unreachable from outside it.
CMD uvicorn h2f.api:app --host 0.0.0.0 --port $PORT
