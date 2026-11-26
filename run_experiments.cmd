@echo off
setlocal
chcp 65001 >nul
python -u "%~dp0bus_lane_corridor\run_experiments.py"
set "experiment_exit_code=%errorlevel%"
echo.
pause
exit /b %experiment_exit_code%
