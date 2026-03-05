@echo off
title BF4 Process Monitor - Установка зависимостей
color 0A

echo ========================================
echo   Установка зависимостей для Process Monitor
echo ========================================
echo.

:: Проверка Python
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Python не установлен!
    echo Скачайте Python с https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [OK] Python найден
echo.

:: Установка pip пакетов
echo Установка необходимых пакетов...

pip install psutil
if %errorLevel% neq 0 (
    echo [WARNING] Не удалось установить psutil
) else (
    echo [OK] psutil установлен
)

:: Попытка установить pydivert (для захвата трафика)
echo.
echo Установка pydivert (для захвата трафика)...
pip install pydivert
if %errorLevel% neq 0 (
    echo [WARNING] Не удалось установить pydivert
    echo Для захвата трафика может потребоваться:
    echo 1. Visual C++ Build Tools
    echo 2. Запуск от имени администратора
) else (
    echo [OK] pydivert установлен
)

:: Установка scapy (альтернатива для захвата)
echo.
echo Установка scapy (альтернативный захват)...
pip install scapy
if %errorLevel% neq 0 (
    echo [WARNING] Не удалось установить scapy
) else (
    echo [OK] scapy установлен
)

echo.
echo ========================================
echo   Установка завершена!
echo ========================================
echo.
echo Для работы Process Monitor:
echo 1. Запустите process_monitor.py от имени администратора
echo 2. Укажите имя процесса (по умолчанию bf4_Server_Final.exe)
echo 3. Нажмите "Начать мониторинг"
echo.
echo Примечание: Для захвата трафика требуются права администратора!
echo.
pause