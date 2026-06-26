#!/usr/bin/env bash
# Build frontend for production
set -e

echo "Building ClipFlow frontend..."
cd frontend
npm run build
echo "Build complete! Output in frontend/dist/"
