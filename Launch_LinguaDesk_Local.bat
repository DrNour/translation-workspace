@echo off
setlocal
cd /d "%~dp0"

title LinguaDesk Local Launcher

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found.
    echo Install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating LinguaDesk virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Could not create the virtual environment.
        pause
        exit /b 1
    )
)

echo Installing or updating LinguaDesk dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
".venv\Scripts\python.exe" -m pip install -r requirements-local.txt
if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
)

where ollama >nul 2>nul
if errorlevel 1 (
    echo Ollama was not found.
    echo Install Ollama from https://ollama.com/download
    pause
    exit /b 1
)

echo Starting Ollama...
start "LinguaDesk Ollama" /min cmd /c "ollama serve"

timeout /t 3 /nobreak >nul

echo Checking local model...
ollama show qwen2.5:14b >nul 2>nul
if errorlevel 1 (
    echo Downloading qwen2.5:14b. This may take several minutes...
    ollama pull qwen2.5:14b
)

echo Starting LinguaDesk...
start "LinguaDesk" cmd /c ""%~dp0.venv\Scripts\python.exe" -m streamlit run "%~dp0app.py""

timeout /t 5 /nobreak >nul
start "" http://localhost:8501

echo LinguaDesk is running.
echo You can close this launcher window.
exit /b 0
