@echo off
cd /d "%~dp0"
echo Dang khoi dong SunHouse (FastAPI + SQL Server)...
start "" "http://127.0.0.1:8765/"
py -3 -m uvicorn app:app --host 127.0.0.1 --port 8765 --reload
pause
