@echo off
chcp 65001
title Проверка портов
color 0A

echo ========================================
echo   ПРОВЕРКА ЗАНЯТОСТИ ПОРТОВ
echo ========================================
echo.

set PORTS=9946 18300 25200

for %%p in (%PORTS%) do (
    echo.
    echo Проверка порта %%p:
    echo ------------------------
    netstat -ano | findstr :%%p
    if errorlevel 1 (
        echo   ✅ Порт %%p свободен
    ) else (
        echo   ⚠ Порт %%p занят
    )
)

echo.
echo ========================================
echo.

:: Спросить, хотим ли освободить порты
set /p choice="Освободить занятые порты? (y/n): "
if /i "%choice%"=="y" (
    echo.
    echo Освобождение портов...
    
    for %%p in (%PORTS%) do (
        for /f "tokens=5" %%a in ('netstat -ano ^| findstr :%%p') do (
            echo   Завершение процесса PID: %%a
            taskkill /F /PID %%a >nul 2>&1
        )
    )
    
    echo.
    echo Повторная проверка:
    for %%p in (%PORTS%) do (
        netstat -ano | findstr :%%p >nul
        if errorlevel 1 (
            echo   ✅ Порт %%p теперь свободен
        ) else (
            echo   ❌ Порт %%p все еще занят
        )
    )
)

pause