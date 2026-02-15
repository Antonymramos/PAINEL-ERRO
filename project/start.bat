@echo off
echo ================================================
echo Starting Basketball Analysis System
echo ================================================
echo.
echo This will start multiple services in separate windows.
echo Make sure PostgreSQL and Redis are running!
echo.
pause

echo Starting Daphne (WebSocket Server)...
start "Daphne Server" cmd /k "venv\Scripts\activate && daphne -b 0.0.0.0 -p 8000 core.asgi:application"

timeout /t 3

echo Starting Celery Worker...
start "Celery Worker" cmd /k "venv\Scripts\activate && celery -A core worker -l info"

echo.
echo ================================================
echo All services started!
echo ================================================
echo.
echo Dashboard: http://localhost:8000/
echo Admin: http://localhost:8000/admin/
echo API: http://localhost:8000/api/
echo.
echo Press any key to stop all services...
pause

taskkill /FI "WindowTitle eq Daphne*" /T /F
taskkill /FI "WindowTitle eq Celery*" /T /F

echo.
echo All services stopped.
pause
