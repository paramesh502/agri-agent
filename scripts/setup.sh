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
echo "  1. Edit backend/.env with your API keys (Anthropic, OpenWeather, data.gov.in)"
echo "  2. Add PDF files to backend/data/pdfs/"
echo "  3. Run: docker-compose up -d postgres chromadb"
echo "  4. Run: cd backend && source .venv/bin/activate && python -m app.rag.ingest"
echo "  5. Run: uvicorn app.main:app --reload  (backend)"
echo "  6. Run: cd frontend && npm run dev  (frontend)"
