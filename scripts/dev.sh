#!/bin/bash
# Start the backend (SQLite by default) and frontend for local development.
# For PostgreSQL, set DATABASE_URL in backend/.env or use docker compose.

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== AgriAgent Dev Server ==="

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

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
