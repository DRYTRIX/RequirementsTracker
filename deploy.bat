@echo off
echo Requirements Tracker Deployment Script
echo =====================================

echo.
echo Choose deployment method:
echo 1. Local development server (Flask)
echo 2. Docker with PostgreSQL
echo 3. Docker with SQLite (minimal)
echo.
set /p choice="Enter your choice (1-3): "

if "%choice%"=="1" goto local
if "%choice%"=="2" goto docker_postgres
if "%choice%"=="3" goto docker_sqlite
echo Invalid choice. Please run the script again.
pause
exit /b 1

:local
echo.
echo Starting local development server...
echo Make sure you have installed dependencies: pip install -r requirements-minimal.txt
echo.
python run.py
goto end

:docker_postgres
echo.
echo Building and starting Docker containers with PostgreSQL...
docker-compose up --build
goto end

:docker_sqlite
echo.
echo Building Docker container with SQLite...
docker build -t requirementstracker .
echo.
echo Starting container...
docker run -p 8080:8080 -v %cd%/data:/data requirementstracker
goto end

:end
echo.
echo Deployment complete!
pause
