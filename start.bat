@echo off
echo ================================
echo Chargeback MVP - Quick Start
echo ================================
echo.

echo [1/5] Checking Docker...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed or not running
    echo Please install Docker Desktop and try again
    pause
    exit /b 1
)
echo ✓ Docker is installed

echo.
echo [2/5] Building Docker images...
docker-compose build

echo.
echo [3/5] Starting services...
docker-compose up -d

echo.
echo [4/5] Waiting for services to be ready...
timeout /t 10 /nobreak >nul

echo.
echo [5/5] Checking service status...
docker-compose ps

echo.
echo ================================
echo Setup Complete!
echo ================================
echo.
echo Services running:
echo - API: http://localhost:8000
echo - API Docs: http://localhost:8000/docs
echo - Health Check: http://localhost:8000/health
echo - Test LLM: http://localhost:8000/test/llm
echo.
echo Useful commands:
echo - View logs: docker-compose logs -f backend
echo - Stop services: docker-compose down
echo - Restart: docker-compose restart backend
echo.
echo Opening API in browser...
start http://localhost:8000/health
echo.
pause
