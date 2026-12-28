@echo off
call "%~dp0scripts\run-local.bat" start %*
exit /b %errorlevel%
