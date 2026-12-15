#!/bin/bash
set -e

echo "=== AgriAgent Setup ==="

# Backend
echo "→ Setting up Python environment..."
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q

cp -n .env.example .env || true
echo "  Edit backend/.env with your API keys"

# Frontend
echo "→ Setting up Node environment..."
cd ../frontend
npm install -q

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit backend/.env with your API keys (Gemini, OpenWeather, data.gov.in)"
echo "  2. Backend:  cd backend && source .venv/bin/activate && uvicorn app.main:app --reload"
echo "  3. Frontend: cd frontend && npm run dev"
echo "  (Optional) Rebuild the knowledge base after editing backend/data/pdfs/:"
echo "             cd backend && python -m app.rag.ingest"
