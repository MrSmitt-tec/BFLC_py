@echo off
title BF4 Master Servers
color 0A
chcp 65001

echo ========================================
echo   ЗАПУСК МАСТЕР-СЕРВЕРОВ BF4
echo ========================================
echo.

:: Проверка прав администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARN] Рекомендуется запуск от имени администратора
    echo.
)

:: Остановка старых процессов
echo Остановка старых процессов...
taskkill /f /im python.exe 2>nul
timeout /t 2 /nobreak >nul

:: Проверка наличия файлов
if not exist "blaze_server.py" (
    echo [ERROR] Файл blaze_server.py не найден!
    echo Текущая папка: %cd%
    dir *.py
    pause
    exit /b 1
)

if not exist "fesl_server.py" (
    echo [ERROR] Файл fesl_server.py не найден!
    pause
    exit /b 1
)

echo.
echo Запуск Blaze сервера...
start "Blaze Server" cmd /k python blaze_server.py
timeout /t 3 /nobreak >nul

echo Запуск FESL сервера...
start "FESL Server" cmd /k python fesl_server.py
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo   ПРОВЕРКА ЗАПУСКА
echo ========================================
echo.

:: Проверка что серверы запустились
timeout /t 5 /nobreak >nul

echo Прослушиваемые порты:
netstat -an | findstr LISTENING | findstr /C:9946 /C:18300 /C:25200
echo.

echo Процессы Python:
tasklist | findstr python
echo.

echo ========================================
echo   ГОТОВО!
echo ========================================
echo.
echo Теперь:
echo 1. Проверьте окна серверов на наличие ошибок
echo 2. Запустите bf4_Server_Final
echo 3. Запустите debugger_fixed_v2.py
echo.
pause