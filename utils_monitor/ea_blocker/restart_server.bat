@echo off
title BF4 Server Redirect
color 0A

echo Перезапуск сервера...
taskkill /f /im bf4_Server_Final.exe 2>nul
timeout /t 2 /nobreak >nul

echo Запуск сервера...
start "" "bf4_Server_Final.exe"

echo Готово!
pause
