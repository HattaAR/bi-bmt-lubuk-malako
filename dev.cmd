@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts/run_dashboard.py --port 8501 --dev
