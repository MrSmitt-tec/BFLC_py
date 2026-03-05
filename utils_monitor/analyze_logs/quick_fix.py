# quick_fix.py
import subprocess
import sys
import os

def run_as_admin():
    """Запрос прав администратора"""
    if sys.platform != 'win32':
        return
        
    import ctypes
    if not ctypes.windll.shell32.IsUserAnAdmin():
        print("⚠ Запуск от имени администратора...")
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit()

def fix_hosts():
    """Исправление hosts файла"""
    hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    
    entries = [
        "127.0.0.1 blaze.battlefield.com",
        "127.0.0.1 fesl.battlefield.com",
        "127.0.0.1 bf4master.ea.com",
        "127.0.0.1 gosredirector.ea.com",
        "127.0.0.1 gosgvaprod-1.ea.com"
    ]
    
    try:
        # Читаем текущий hosts
        with open(hosts_path, 'r') as f:
            content = f.read()
            
        # Добавляем недостающие записи
        added = 0
        with open(hosts_path, 'a') as f:
            f.write("\n# BF4 Redirect\n")
            for entry in entries:
                if entry not in content:
                    f.write(entry + "\n")
                    added += 1
                    
        print(f"✅ Добавлено {added} записей в hosts")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

def fix_portproxy():
    """Настройка portproxy"""
    rules = [
        (9946, 9946),
        (18300, 18300),
        (17480, 17480)
    ]
    
    try:
        # Очищаем старые правила
        subprocess.run(['netsh', 'interface', 'portproxy', 'reset'], check=True)
        print("✅ Очищены старые правила")
        
        # Добавляем новые
        for listen_port, connect_port in rules:
            cmd = [
                'netsh', 'interface', 'portproxy', 'add', 'v4tov4',
                f'listenport={listen_port}',
                'listenaddress=0.0.0.0',
                f'connectport={connect_port}',
                'connectaddress=127.0.0.1'
            ]
            subprocess.run(cmd, check=True)
            print(f"✅ Порт {listen_port} -> 127.0.0.1:{connect_port}")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")

def check_firewall():
    """Проверка брандмауэра"""
    ports = [9946, 18300, 17480, 25200, 42100]
    
    for port in ports:
        try:
            # Проверяем, открыт ли порт
            cmd = f'netsh advfirewall firewall show rule name="BF4 Port {port}"'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if "No rules match" in result.stdout:
                # Создаем правило
                cmd = f'netsh advfirewall firewall add rule name="BF4 Port {port}" dir=in action=allow protocol=TCP localport={port}'
                subprocess.run(cmd, shell=True)
                print(f"✅ Создано правило для порта {port}")
            else:
                print(f"✅ Порт {port} уже открыт")
                
        except Exception as e:
            print(f"❌ Ошибка с портом {port}: {e}")

def main():
    print("=" * 60)
    print("БЫСТРОЕ ИСПРАВЛЕНИЕ ДЛЯ BF4 SERVER")
    print("=" * 60)
    
    # Запускаем от администратора
    run_as_admin()
    
    print("\n1. Исправление hosts файла...")
    fix_hosts()
    
    print("\n2. Настройка portproxy...")
    fix_portproxy()
    
    print("\n3. Проверка брандмауэра...")
    check_firewall()
    
    print("\n4. Очистка DNS кеша...")
    subprocess.run(['ipconfig', '/flushdns'], capture_output=True)
    
    print("\n" + "=" * 60)
    print("✅ ВСЕ ИСПРАВЛЕНИЯ ПРИМЕНЕНЫ")
    print("=" * 60)
    print("\nТеперь:")
    print("1. Перезапустите bf4_Server_Final")
    print("2. Запустите simplified_debugger.py снова")
    print("3. Проверьте, появились ли соединения")

if __name__ == "__main__":
    main()