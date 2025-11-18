#!/bin/bash

echo "Stopping all CSR Validation services..."

docker-compose -f docker-compose.dev.yml down
docker-compose -f docker-compose.prod.yml down

echo ""
echo "All services stopped."
