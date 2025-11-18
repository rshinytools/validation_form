#!/bin/bash

echo "==================================="
echo "CSR Validation Form Generator"
echo "PRODUCTION MODE"
echo "==================================="
echo ""
echo "Starting production environment..."
echo "This will start:"
echo "- Backend API (http://localhost:8000)"
echo "- Frontend UI (http://localhost:3000)"
echo "- PostgreSQL Database"
echo ""
echo "Production features:"
echo "- Optimized builds"
echo "- Auto-restart on failure"
echo "- Gunicorn for backend"
echo "- Standalone Next.js build"
echo ""

docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up --build -d

echo ""
echo "Production environment started successfully!"
echo ""
echo "Access the application at: http://localhost:3000"
echo "API documentation at: http://localhost:8000/docs"
echo ""
echo "To view logs: docker-compose -f docker-compose.prod.yml logs -f"
echo "To stop: docker-compose -f docker-compose.prod.yml down"
echo ""
