@echo off
title IT Portal Server
cd /d %~dp0

echo [IT Portal] 起動しています...
pip install -r requirements.txt -q

echo [IT Portal] http://localhost:5000 で起動中
echo [IT Portal] 社内からは http://%COMPUTERNAME%:5000 でアクセスできます
echo [IT Portal] 停止するには Ctrl+C を押してください
echo.

waitress-serve --port=5000 --host=0.0.0.0 wsgi:application
pause
