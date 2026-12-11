@echo off
cd /d "%~dp0"
python sound_test.py %*
if errorlevel 1 pause
