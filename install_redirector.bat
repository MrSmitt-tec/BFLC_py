@echo off
title BF4 Traffic Redirector Installer
color 0A

echo ========================================
echo   BF4 Traffic Redirector - Установка
echo ========================================
echo.

:: Проверка прав администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Этот скрипт должен быть запущен от имени администратора!
    echo         Нажмите правой кнопкой мыши и выберите "Запуск от имени администратора"
    pause
    exit /b 1
)

echo [OK] Права администратора получены
echo.

:: Создание правил в Windows Firewall
echo Настройка брандмауэра Windows...
netsh advfirewall firewall add rule name="BF4 Redirector TCP" dir=in action=allow protocol=TCP localport=9946,9947,18300,18301,9988 >nul
netsh advfirewall firewall add rule name="BF4 Redirector UDP" dir=in action=allow protocol=UDP localport=25200,36500,42100 >nul
echo [OK] Правила брандмауэра созданы
echo.

:: Добавление записей в hosts файл
echo Настройка hosts файла...
set HOSTS_FILE=%SystemRoot%\System32\drivers\etc\hosts
set TEMP_HOSTS=%TEMP%\hosts.tmp

:: Создаем резервную копию
copy %HOSTS_FILE% %HOSTS_FILE%.backup >nul
echo [OK] Создана резервная копия hosts файла

:: Добавляем наши записи
echo. >> %HOSTS_FILE%
echo # BF4 Redirector entries >> %HOSTS_FILE%
echo 127.0.0.1 blaze.battlefield.com >> %HOSTS_FILE%
echo 127.0.0.1 fesl.battlefield.com >> %HOSTS_FILE%
echo 127.0.0.1 bf4master.ea.com >> %HOSTS_FILE%
echo 127.0.0.1 bf4.fesl.ea.com >> %HOSTS_FILE%
echo 127.0.0.1 battlefield.com >> %HOSTS_FILE%
echo 127.0.0.1 ea.com >> %HOSTS_FILE%
echo 127.0.0.1 gosredirector.ea.com >> %HOSTS_FILE%
echo 127.0.0.1 gosgvaprod-1.ea.com >> %HOSTS_FILE%

echo [OK] Записи добавлены в hosts файл
echo.

:: Отключение DNS кеша
echo Очистка DNS кеша...
ipconfig /flushdns >nul
echo [OK] DNS кеш очищен
echo.

:: Создание ярлыка для запуска
echo Создание ярлыка на рабочем столе...
set SCRIPT_DIR=%~dp0
set DESKTOP=%USERPROFILE%\Desktop
set SHORTCUT=%DESKTOP%\BF4 Redirector.lnk

:: Создание VBS скрипта для создания ярлыка
echo Set oWS = WScript.CreateObject("WScript.Shell") > %TEMP%\make_shortcut.vbs
echo sLinkFile = "%SHORTCUT%" >> %TEMP%\make_shortcut.vbs
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %TEMP%\make_shortcut.vbs
echo oLink.TargetPath = "%SCRIPT_DIR%redirector.py" >> %TEMP%\make_shortcut.vbs
echo oLink.Arguments = "" >> %TEMP%\make_shortcut.vbs
echo oLink.Description = "BF4 Traffic Redirector" >> %TEMP%\make_shortcut.vbs
echo oLink.WorkingDirectory = "%SCRIPT_DIR%" >> %TEMP%\make_shortcut.vbs
echo oLink.Save >> %TEMP%\make_shortcut.vbs

cscript /nologo %TEMP%\make_shortcut.vbs
del %TEMP%\make_shortcut.vbs
echo [OK] Ярлык создан на рабочем столе
echo.

echo ========================================
echo   Установка завершена успешно!
echo ========================================
echo.
echo Инструкция по использованию:
echo 1. Запустите ваш мастер-сервер (Blaze + FESL)
echo 2. Запустите редиректор (с рабочего стола или redirector.py)
echo 3. Запустите bf4_Server_Final
echo 4. Запустите клиент Battlefield 4
echo.
echo Важно: Редиректор должен быть запущен от имени администратора!
echo.
pause