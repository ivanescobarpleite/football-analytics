@echo off
setlocal

cd /d "%~dp0.."

if not exist "logs" mkdir "logs"

echo ======================================== >> logs\update.log
echo Update started: %date% %time% >> logs\update.log

".venv\Scripts\python.exe" -m src.predict_upcoming >> logs\update.log 2>&1

set "RESULT=%ERRORLEVEL%"

echo Exit code: %RESULT% >> logs\update.log
echo Update finished: %date% %time% >> logs\update.log

exit /b %RESULT%