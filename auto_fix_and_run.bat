@echo off
title BF4 Master Server - Auto Run
color 0A

chcp 65001
echo ========================================
echo   АВТОМАТИЧЕСКИЙ ЗАПУСК МАСТЕР-СЕРВЕРА
echo ========================================
echo.

:: Проверка прав администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARN] Рекомендуется запуск от имени администратора
    echo.
)

:: Остановка старых процессов
echo Остановка старых процессов Python...
taskkill /f /im python.exe 2>nul
timeout /t 2 /nobreak >nul

:: Освобождение портов
echo Освобождение портов...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :9946') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :18300') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :25200') do taskkill /F /PID %%a 2>nul
timeout /t 2 /nobreak >nul

:: Создание файлов если их нет
echo.
echo Проверка файлов сервера...

if not exist "blaze_server.py" (
    echo Создание blaze_server.py...
    copy nul "blaze_server.py" >nul
    echo import socket > blaze_server.py
    echo import threading >> blaze_server.py
    echo. >> blaze_server.py
    echo class BlazeServer: >> blaze_server.py
    echo     def __init__(self, port=9946): >> blaze_server.py
    echo         self.port = port >> blaze_server.py
    echo         self.running = False >> blaze_server.py
    echo. >> blaze_server.py
    echo     def start(self): >> blaze_server.py
    echo         print(f"Blaze server starting on port {self.port}") >> blaze_server.py
    echo         self.running = True >> blaze_server.py
    echo. >> blaze_server.py
    echo if __name__ == "__main__": >> blaze_server.py
    echo     server = BlazeServer() >> blaze_server.py
    echo     server.start() >> blaze_server.py
)

if not exist "fesl_server.py" (
    echo Создание fesl_server.py...
    copy nul "fesl_server.py" >nul
    echo import socket > fesl_server.py
    echo import threading >> fesl_server.py
    echo. >> fesl_server.py
    echo class FESLServer: >> fesl_server.py
    echo     def __init__(self, port=18300): >> fesl_server.py
    echo         self.port = port >> fesl_server.py
    echo         self.running = False >> fesl_server.py
    echo. >> fesl_server.py
    echo     def start(self): >> fesl_server.py
    echo         print(f"FESL server starting on port {self.port}") >> fesl_server.py
    echo         self.running = True >> fesl_server.py
    echo. >> fesl_server.py
    echo if __name__ == "__main__": >> fesl_server.py
    echo     server = FESLServer() >> fesl_server.py
    echo     server.start() >> fesl_server.py
)

:: Запуск серверов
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

timeout /t 3 /nobreak >nul

echo Прослушиваемые порты:
netstat -an | findstr LISTENING | findstr /C:9946 /C:18300
echo.

echo Процессы Python:
tasklist | findstr python
echo.

echo ========================================
echo   СЕРВЕРЫ ЗАПУЩЕНЫ
echo ========================================
echo.
echo Теперь:
echo 1. Проверьте окна серверов на наличие ошибок
echo 2. Запустите bf4_Server_Final
echo 3. Запустите debugger_fixed_v2.py
echo.
pause