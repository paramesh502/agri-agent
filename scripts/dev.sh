#!/bin/bash
# Start all services for local development

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== AgriAgent Dev Server ==="

# Start infra
echo "→ Starting Postgres + ChromaDB..."
docker-compose -f "$ROOT/docker-compose.yml" up -d postgres chromadb
echo "  Waiting for services to be ready..."
sleep 5

# Backend
echo "→ Starting FastAPI backend..."
cd "$ROOT/backend"
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# Frontend
echo "→ Starting Next.js frontend..."
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ AgriAgent running!"
echo "   Frontend: http://localhost:3000"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; docker-compose -f $ROOT/docker-compose.yml stop postgres chromadb" EXIT
wait
