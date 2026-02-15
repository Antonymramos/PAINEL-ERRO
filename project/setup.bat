@echo off
echo ================================================
echo Basketball Analysis System - Setup Script
echo ================================================
echo.

echo [1/6] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo [2/6] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo [3/6] Installing Python dependencies...
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo [4/6] Installing Playwright browsers...
playwright install chromium
if errorlevel 1 (
    echo WARNING: Failed to install Playwright browsers
)

echo [5/6] Creating .env file...
if not exist .env (
    copy .env.example .env
    echo .env file created. Please edit it with your configurations.
) else (
    echo .env file already exists. Skipping...
)

echo [6/6] Running Django migrations...
python manage.py makemigrations
python manage.py migrate
if errorlevel 1 (
    echo ERROR: Failed to run migrations
    echo Make sure PostgreSQL is running and configured correctly
    pause
    exit /b 1
)

echo.
echo ================================================
echo Setup completed successfully!
echo ================================================
echo.
echo Next steps:
echo 1. Edit .env file with your configurations
echo 2. Create superuser: python manage.py createsuperuser
echo 3. Start Redis: redis-server
echo 4. Start server: daphne -b 0.0.0.0 -p 8000 core.asgi:application
echo 5. Start Celery worker: celery -A core worker -l info
echo.
pause
