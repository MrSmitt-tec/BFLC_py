@echo off
title Clean Server Start
color 0A

echo Очистка портов...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :9946') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :18300') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :25200') do taskkill /F /PID %%a 2>nul

timeout /t 2 /nobreak >nul

echo Запуск мастер-серверов...
start "Blaze Server" python blaze_server.py
timeout /t 2 /nobreak >nul
start "FESL Server" python fesl_server.py

echo Готово!
pause
