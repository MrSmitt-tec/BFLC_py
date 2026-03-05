@echo off
title BF4 Master Server Launcher
color 0A

chcp 65001
echo ========================================
echo   ЗАПУСК МАСТЕР-СЕРВЕРА BF4
echo ========================================
echo.

:: Проверка прав администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARN] Запустите от имени администратора для лучшей работы
)

:: Очистка портов
echo Очистка портов...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :9946') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :18300') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :25200') do taskkill /F /PID %%a 2>nul
timeout /t 2 /nobreak >nul

:: Запуск мастер-сервера
echo.
echo Запуск мастер-сервера...
start "Blaze Server" python blaze_server.py
timeout /t 2 /nobreak >nul
start "FESL Server" python fesl_server.py

echo.
echo ========================================
echo   МАСТЕР-СЕРВЕР ЗАПУЩЕН
echo ========================================
echo.
echo Проверьте окна серверов на наличие ошибок
echo Затем запустите bf4_Server_Final
echo.
pause
