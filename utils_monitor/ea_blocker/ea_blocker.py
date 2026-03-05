# ea_blocker.py
import subprocess
import os
import sys
import ctypes

def run_as_admin():
    """Запуск от имени администратора"""
    if ctypes.windll.shell32.IsUserAnAdmin():
        return True
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

def block_ea_connection():
    """Блокировка конкретного подключения к EA"""
    
    print("=" * 60)
    print("БЛОКИРОВЩИК ПОДКЛЮЧЕНИЙ К EA")
    print("=" * 60)
    
    # Данные из вашего лога
    ea_ip = "159.153.38.47"
    ea_port = 10033
    
    print(f"\n⚠ Обнаружено подключение к EA:")
    print(f"  IP: {ea_ip}")
    print(f"  Порт: {ea_port}")
    
    # 1. Блокировка через Windows Firewall
    print("\n1. Добавление правила в брандмауэр...")
    
    # Блокировка по IP
    cmd1 = f'netsh advfirewall firewall add rule name="Block EA Server IP" dir=out action=block remoteip={ea_ip}'
    result1 = subprocess.run(cmd1, shell=True, capture_output=True, text=True)
    
    # Блокировка по порту
    cmd2 = f'netsh advfirewall firewall add rule name="Block EA Port 10033" dir=out action=block protocol=TCP remoteport={ea_port}'
    result2 = subprocess.run(cmd2, shell=True, capture_output=True, text=True)
    
    if result1.returncode == 0 and result2.returncode == 0:
        print("  ✅ Правила брандмауэра добавлены")
    else:
        print("  ❌ Ошибка добавления правил")
        
    # 2. Перенаправление через hosts (для DNS имен)
    print("\n2. Добавление записей в hosts файл...")
    
    hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    ea_domains = [
        "blaze.battlefield.com",
        "fesl.battlefield.com",
        "bf4master.ea.com",
        "gosredirector.ea.com"
    ]
    
    try:
        with open(hosts_path, 'a') as f:
            f.write("\n# EA Server Redirect\n")
            for domain in ea_domains:
                f.write(f"127.0.0.1 {domain}\n")
        print("  ✅ Записи добавлены в hosts")
    except Exception as e:
        print(f"  ❌ Ошибка: {e}")
        
    # 3. Перенаправление через portproxy
    print("\n3. Настройка перенаправления портов...")
    
    # Очищаем старые правила
    subprocess.run("netsh interface portproxy reset", shell=True)
    
    # Добавляем перенаправление на локальный мастер-сервер
    local_master_ip = "127.0.0.1"  # IP вашего мастер-сервера
    
    # Для порта 10033 (который использует сервер)
    cmd3 = f'netsh interface portproxy add v4tov4 listenport={ea_port} listenaddress=0.0.0.0 connectport={ea_port} connectaddress={local_master_ip}'
    subprocess.run(cmd3, shell=True)
    
    # Также для стандартных портов на всякий случай
    for port in [9946, 18300, 25200]:
        cmd = f'netsh interface portproxy add v4tov4 listenport={port} listenaddress=0.0.0.0 connectport={port} connectaddress={local_master_ip}'
        subprocess.run(cmd, shell=True)
        
    print(f"  ✅ Порты перенаправлены на {local_master_ip}")
    
    # 4. Создание rules.txt для ручной проверки
    with open("ea_redirect_rules.txt", "w") as f:
        f.write("ПРАВИЛА ДЛЯ ПЕРЕНАПРАВЛЕНИЯ\n")
        f.write("=" * 40 + "\n\n")
        f.write(f"IP для блокировки: {ea_ip}\n")
        f.write(f"Порт для перенаправления: {ea_port}\n\n")
        f.write("Команды для брандмауэра:\n")
        f.write(f"netsh advfirewall firewall add rule name=\"Block EA Server IP\" dir=out action=block remoteip={ea_ip}\n")
        f.write(f"netsh advfirewall firewall add rule name=\"Block EA Port 10033\" dir=out action=block protocol=TCP remoteport={ea_port}\n\n")
        f.write("Записи для hosts:\n")
        for domain in ea_domains:
            f.write(f"127.0.0.1 {domain}\n")
            
    print(f"\n✅ Правила сохранены в ea_redirect_rules.txt")
    
    # 5. Проверка созданных правил
    print("\n4. Проверка созданных правил...")
    
    result = subprocess.run("netsh interface portproxy show all", shell=True, capture_output=True, text=True)
    print(result.stdout)
    
    print("\n" + "=" * 60)
    print("ГОТОВО! Теперь:")
    print("1. Перезапустите bf4_Server_Final")
    print("2. Запустите debugger_fixed_v2.py снова")
    print("3. Проверьте, не появляются ли новые подключения к EA")
    print("=" * 60)

def remove_ea_block():
    """Удаление правил блокировки"""
    print("Удаление правил блокировки...")
    
    # Удаляем правила брандмауэра
    subprocess.run("netsh advfirewall firewall delete rule name=\"Block EA Server IP\"", shell=True)
    subprocess.run("netsh advfirewall firewall delete rule name=\"Block EA Port 10033\"", shell=True)
    
    # Сбрасываем portproxy
    subprocess.run("netsh interface portproxy reset", shell=True)
    
    print("✅ Правила удалены")

if __name__ == "__main__":
    run_as_admin()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--remove":
        remove_ea_block()
    else:
        block_ea_connection()
    
    input("\nНажмите Enter для выхода...")