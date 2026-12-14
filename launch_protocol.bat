@echo off
cd /d "%~dp0"
py "%~dp0app\protocol_handler.py" "%~1"
