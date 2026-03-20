@echo off
echo Starting NBA Predictor...

start "ML Service" cmd /k "cd /d %~dp0ml && python api.py"
timeout /t 2 /nobreak >nul
start "C# API" cmd /k "cd /d %~dp0backend\NbaPredictorAPI && dotnet run"
timeout /t 2 /nobreak >nul
start "Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo All services starting...
echo Frontend: http://localhost:3000
echo C# API:   http://localhost:5000
echo ML API:   http://localhost:5050
echo.
pause
