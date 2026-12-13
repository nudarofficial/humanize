@echo off
setlocal
rem Humanize functional tests, named mode: Humanize is asked for by name (see kit.json for each agent).
rem Extra options can follow, for example: run-tests-named.cmd --agents claude --cases en-review-ai
rem Results: runs\<date-time>-named\ and runs\<date-time>-named.zip in this folder. Earlier runs are kept.
rem No .pyc cache files in this folder.
set PYTHONDONTWRITEBYTECODE=1
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0run_tests.py" --mode named %*
) else (
  python "%~dp0run_tests.py" --mode named %*
)
echo.
echo Finished. You can close this window.
pause
