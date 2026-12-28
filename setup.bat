@echo off
call "%~dp0scripts\run-local.bat" setup %*
exit /b %errorlevel%
