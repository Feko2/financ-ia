#!/usr/bin/env bash
set -euo pipefail

echo "=== Financ.ia Setup ==="
echo ""

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "Docker is required. Install: https://docs.docker.com/get-docker/"; exit 1; }
command -v docker compose >/dev/null 2>&1 || command -v docker-compose >/dev/null 2>&1 || { echo "Docker Compose is required."; exit 1; }

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example"
    echo "  -> Edit .env to add your BANXICO_API_TOKEN (optional but recommended)"
fi

echo ""
echo "Starting infrastructure (PostgreSQL, Redis, Ollama)..."
docker compose up -d db redis ollama

echo ""
echo "Waiting for services to be healthy..."
sleep 5

echo ""
echo "Pulling LLM models (this may take a while on first run)..."
docker compose exec ollama ollama pull llama3.1:8b || echo "  -> You can pull models later: docker compose exec ollama ollama pull llama3.1:8b"

echo ""
echo "Starting backend and running migrations..."
docker compose up -d backend celery_worker

echo ""
echo "Starting frontend..."
docker compose up -d frontend

echo ""
echo "=== Setup Complete ==="
echo ""
echo "  Backend API:   http://localhost:8000"
echo "  API Docs:      http://localhost:8000/docs"
echo "  Frontend:      http://localhost:3000"
echo "  Ollama:        http://localhost:11434"
echo ""
echo "Next steps:"
echo "  1. Seed sample data:  curl -X POST http://localhost:8000/api/ingest/trigger-all"
echo "  2. Open the dashboard: http://localhost:3000"
echo ""
