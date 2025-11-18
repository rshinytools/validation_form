@echo off
echo ===================================
echo Cleaning up Docker containers and volumes
echo ===================================
echo.
echo This will remove all containers and volumes
echo Press Ctrl+C to cancel, or
pause

docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.prod.yml down -v

echo.
echo Cleanup complete!
echo You can now run start-dev.bat or start-prod.bat
echo.
pause
