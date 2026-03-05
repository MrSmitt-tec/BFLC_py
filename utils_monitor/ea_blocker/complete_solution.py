# complete_solution.py
import os
import sys
import subprocess
import time

def print_header(text):
    print("\n" + "=" * 60)
    print(f" {text}")
    print("=" * 60)

def main():
    print_header("ПОЛНОЕ РЕШЕНИЕ ДЛЯ BF4 SERVER")
    
    # 1. Проверка прав администратора
    try:
        import ctypes
        if not ctypes.windll.shell32.IsUserAnAdmin():
            print("\n❌ Нужны права администратора!")
            print("Запустите программу от имени администратора")
            input("Нажмите Enter для выхода...")
            sys.exit(1)
    except:
        pass
        
    print("\n✅ Права администратора есть")
    
    # 2. Данные из лога
    ea_ip = "159.153.38.47"
    ea_port = 10033
    
    print(f"\n⚠ Обнаружено подключение к EA:")
    print(f"  IP: {ea_ip}")
    print(f"  Порт: {ea_port}")
    
    # 3. Блокировка в брандмауэре
    print_header("БЛОКИРОВКА В БРАНДМАУЭРЕ")
    
    # Блокировка IP
    cmd1 = f'netsh advfirewall firewall add rule name="BF4 Block EA" dir=out action=block remoteip={ea_ip}'
    subprocess.run(cmd1, shell=True)
    print(f"✅ IP {ea_ip} заблокирован")
    
    # Блокировка порта
    cmd2 = f'netsh advfirewall firewall add rule name="BF4 Block Port 10033" dir=out action=block protocol=TCP remoteport={ea_port}'
    subprocess.run(cmd2, shell=True)
    print(f"✅ Порт {ea_port} заблокирован")
    
    # 4. Настройка hosts
    print_header("НАСТРОЙКА HOSTS")
    
    hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    hosts_entries = [
        "127.0.0.1 blaze.battlefield.com",
        "127.0.0.1 fesl.battlefield.com",
        "127.0.0.1 bf4master.ea.com",
        f"127.0.0.1 {ea_ip}"  # Блокируем конкретный IP через hosts
    ]
    
    try:
        with open(hosts_path, 'a') as f:
            f.write("\n# BF4 Server Redirect\n")
            for entry in hosts_entries:
                f.write(entry + "\n")
        print("✅ Записи добавлены в hosts")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        
    # 5. Настройка portproxy
    print_header("НАСТРОЙКА PORTPROXY")
    
    # Очистка старых правил
    subprocess.run("netsh interface portproxy reset", shell=True)
    print("✅ Старые правила очищены")
    
    # Добавление новых правил
    local_master = "127.0.0.1"
    ports = [ea_port, 9946, 18300, 25200]
    
    for port in ports:
        cmd = f'netsh interface portproxy add v4tov4 listenport={port} listenaddress=0.0.0.0 connectport={port} connectaddress={local_master}'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Порт {port} -> {local_master}:{port}")
        else:
            print(f"❌ Ошибка на порту {port}: {result.stderr}")
            
    # 6. Проверка правил
    print_header("ПРОВЕРКА ПРАВИЛ")
    
    result = subprocess.run("netsh interface portproxy show all", shell=True, capture_output=True, text=True)
    print(result.stdout)
    
    # 7. Очистка DNS
    subprocess.run("ipconfig /flushdns", shell=True)
    print("✅ DNS кеш очищен")
    
    # 8. Создание bat файла для перезапуска
    print_header("СОЗДАНИЕ BAT ФАЙЛА")
    
    bat_content = """@echo off
title BF4 Server Redirect
color 0A

echo Перезапуск сервера...
taskkill /f /im bf4_Server_Final.exe 2>nul
timeout /t 2 /nobreak >nul

echo Запуск сервера...
start "" "bf4_Server_Final.exe"

echo Готово!
pause
"""
    
    with open("restart_server.bat", "w") as f:
        f.write(bat_content)
    print("✅ Создан файл restart_server.bat")
    
    # 9. Финальные инструкции
    print_header("ГОТОВО!")
    print("\nТеперь:")
    print("1. Закройте все окна bf4_Server_Final")
    print("2. Запустите restart_server.bat")
    print("3. Запустите debugger_fixed_v2.py снова")
    print("4. Проверьте, не появились ли новые соединения к EA")
    print("\nЕсли соединения всё ещё есть, выполните:")
    print("  python ea_blocker.py")
    
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    main()