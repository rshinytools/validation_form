#!/bin/bash

echo "==================================="
echo "CSR Validation Form Generator"
echo "DEVELOPMENT MODE"
echo "==================================="
echo ""
echo "Starting development environment..."
echo "This will start:"
echo "- Backend API (http://localhost:8000)"
echo "- Frontend UI (http://localhost:3000)"
echo "- PostgreSQL Database"
echo ""

docker-compose -f docker-compose.dev.yml down
docker-compose -f docker-compose.dev.yml up --build
