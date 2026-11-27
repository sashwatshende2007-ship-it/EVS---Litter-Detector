@echo off
echo ========================================================
echo   EcoVision AI: AI-Powered Litter Detection & Hotspots
echo ========================================================
echo.
echo Initializing database and benchmark demonstration data...
python seed_data.py
echo.
echo Starting EcoVision AI Web Application on http://localhost:5000 ...
echo Press Ctrl+C to terminate the server.
echo.
python app.py
pause
