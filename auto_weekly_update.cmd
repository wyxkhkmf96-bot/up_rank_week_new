@echo off
REM Launcher for scheduled task "ChargingUP-WeeklyRank" (Mon 11:40, runs as the logged-in user).
REM Must stay ASCII-only: cmd.exe reads it as GBK.
REM Logs: log\auto_weekly_task.log (this launcher), log\auto_weekly_YYYYmmdd_HHMMSS.log (details).
REM Args are passed through: --dry-run, --no-push

setlocal
set BASE=C:\Users\dengyuting02\WorkBuddy\20260514140206
set PY=C:\Users\dengyuting02\AppData\Local\Programs\Python\Python312\python.exe
set PYTHONIOENCODING=utf-8
set TASKLOG=%BASE%\log\auto_weekly_task.log

cd /d "%BASE%"
if not exist "%BASE%\log" mkdir "%BASE%\log"

echo ============================================ >> "%TASKLOG%"
echo [%DATE% %TIME%] task started >> "%TASKLOG%"
"%PY%" "%BASE%\auto_weekly_update.py" %* >> "%TASKLOG%" 2>&1
set RC=%ERRORLEVEL%
echo [%DATE% %TIME%] finished, exit code=%RC% >> "%TASKLOG%"
exit /b %RC%
