@echo off
title Проверка статуса мастер-сервера
color 0A

chcp 65001               
echo ========================================
echo   СТАТУС МАСТЕР-СЕРВЕРА
echo ========================================
echo.

echo Прослушиваемые порты:
netstat -an | findstr LISTENING | findstr /C:9946 /C:18300 /C:25200
echo.

echo Процессы Python:
tasklist | findstr python
echo.

echo Правила брандмауэра:
netsh advfirewall firewall show rule name="BF4 Server Port*" | findstr "Rule Name:"
echo.

echo ========================================
pause
