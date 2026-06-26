#!/usr/bin/env bash
# Start both frontend and backend dev servers
set -e

echo "=== ClipFlow Development Server ==="
echo ""

# Install root deps
if [ ! -d "node_modules" ]; then
  echo "Installing root dependencies..."
  npm install --silent
fi

# Install frontend deps
if [ ! -d "frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  cd frontend && npm install --silent && cd ..
fi

# Install backend deps
if ! python3 -c "import fastapi" 2>/dev/null; then
  echo "Installing backend dependencies..."
  cd backend && pip install -r requirements.txt --quiet && cd ..
fi

echo "Starting servers..."
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000"
echo "  API docs: http://localhost:8000/docs"
echo ""

# Start backend in background
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Start frontend
cd frontend && npx vite --host 0.0.0.0 --port 5173

# Cleanup
kill $BACKEND_PID 2>/dev/null || true
