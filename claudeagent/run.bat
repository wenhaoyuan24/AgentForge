@echo off
REM ClaudeAgent Quick Start Script for Windows

REM Change to project root directory
cd /d "%~dp0\.."

REM Set PYTHONPATH
set "PYTHONPATH=%CD%\claudeagent\src;%PYTHONPATH%"

REM Check if no arguments provided
if "%~1"=="" (
    echo Usage: run.bat -p "your prompt"
    echo        run.bat --web
    exit /b 1
)

REM Check if web mode
if "%~1"=="--web" (
    echo Starting DeepAgent Web Server...
    echo Server will be available at http://localhost:9999
    python -m uvicorn claudeagent.ui.web.server:create_app --host 127.0.0.1 --port 9999
    goto :eof
)

REM Run CLI mode
python claudeagent\src\cli.py %*
