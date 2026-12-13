@echo off
setlocal
rem Humanize functional tests, automatic mode: each agent decides whether to load Humanize.
rem Extra options can follow, for example: run-tests.cmd --agents claude --cases en-review-ai
rem Results: runs\<date-time>-auto\ and runs\<date-time>-auto.zip in this folder. Earlier runs are kept.
rem No .pyc cache files in this folder.
set PYTHONDONTWRITEBYTECODE=1
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0run_tests.py" --mode auto %*
) else (
  python "%~dp0run_tests.py" --mode auto %*
)
echo.
echo Finished. You can close this window.
pause
