#!/usr/bin/env bash
# Install all dependencies
set -e

echo "Installing all dependencies..."

# Root
npm install

# Frontend
cd frontend
npm install
cd ..

# Backend
cd backend
pip install -r requirements.txt
cd ..

echo "All dependencies installed successfully!"
