@echo off
echo ============================================================
echo   FindIt AI Backend - FastAPI + MobileNetV2 ML Service
echo ============================================================
echo.
echo Starting FastAPI server on http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Press CTRL+C to stop the server.
echo.

cd /d "%~dp0.."
"C:\Users\tharu\AppData\Local\Python\pythoncore-3.15-64\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

pause
