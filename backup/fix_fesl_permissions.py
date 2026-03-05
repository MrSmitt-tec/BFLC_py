# fix_fesl_permissions.py
import subprocess
import socket
import psutil
import sys
import ctypes

def run_as_admin():
    """Запуск от имени администратора"""
    if ctypes.windll.shell32.IsUserAnAdmin():
        return True
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

def find_process_using_port(port):
    """Поиск процесса, использующего порт"""
    for proc in psutil.process_iter(['pid', 'name', 'connections']):
        try:
            for conn in proc.connections():
                if conn.laddr and conn.laddr.port == port:
                    return proc
        except:
            pass
    return None

def kill_process_on_port(port):
    """Завершение процесса, занимающего порт"""
    proc = find_process_using_port(port)
    if proc:
        print(f"🔍 Процесс {proc.info['name']} (PID: {proc.info['pid']}) использует порт {port}")
        choice = input(f"Завершить процесс? (y/n): ")
        if choice.lower() == 'y':
            try:
                proc.terminate()
                proc.wait(timeout=3)
                print(f"✅ Процесс завершен")
                return True
            except:
                try:
                    proc.kill()
                    print(f"✅ Процесс принудительно завершен")
                    return True
                except:
                    print(f"❌ Не удалось завершить процесс")
    return False

def check_port_availability(port):
    """Проверка доступности порта"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result != 0

def release_port(port):
    """Освобождение порта"""
    print(f"\n🔧 Обработка порта {port}...")
    
    # Проверяем, свободен ли порт
    if check_port_availability(port):
        print(f"✅ Порт {port} уже свободен")
        return True
        
    # Ищем процесс
    proc = find_process_using_port(port)
    if proc:
        print(f"⚠ Порт {port} занят процессом: {proc.info['name']} (PID: {proc.info['pid']})")
        
        # Пытаемся завершить
        try:
            proc.terminate()
            proc.wait(timeout=2)
            print(f"✅ Процесс завершен")
        except:
            try:
                proc.kill()
                print(f"✅ Процесс принудительно завершен")
            except:
                print(f"❌ Не удалось завершить процесс")
                
    # Если порт все еще занят, используем netsh
    if not check_port_availability(port):
        print(f"⚠ Порт {port} все еще занят, используем netsh...")
        
        # Находим процесс через netstat
        result = subprocess.run(f'netstat -ano | findstr :{port}', 
                              shell=True, capture_output=True, text=True)
        lines = result.stdout.strip().split('\n')
        
        for line in lines:
            if 'LISTENING' in line:
                parts = line.split()
                pid = parts[-1]
                print(f"  Найден процесс с PID: {pid}")
                
                # Завершаем процесс
                subprocess.run(f'taskkill /F /PID {pid}', shell=True)
                
    # Финальная проверка
    if check_port_availability(port):
        print(f"✅ Порт {port} успешно освобожден")
        return True
    else:
        print(f"❌ Не удалось освободить порт {port}")
        return False

def configure_firewall():
    """Настройка брандмауэра для портов"""
    print("\n🔧 Настройка брандмауэра...")
    
    ports = [9946, 18300, 25200]
    
    for port in ports:
        # Удаляем старые правила
        subprocess.run(f'netsh advfirewall firewall delete rule name="BF4 Server Port {port}"', 
                      shell=True)
        
        # Добавляем разрешающее правило
        cmd = (f'netsh advfirewall firewall add rule name="BF4 Server Port {port}" '
               f'dir=in action=allow protocol=TCP localport={port}')
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ Правило для порта {port} добавлено")
        else:
            print(f"❌ Ошибка для порта {port}: {result.stderr}")

def check_admin_rights():
    """Проверка прав администратора"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def main():
    print("=" * 60)
    print("ИСПРАВЛЕНИЕ ПРАВ ДОСТУПА ДЛЯ FESL СЕРВЕРА")
    print("=" * 60)
    
    # Проверка прав администратора
    if not check_admin_rights():
        print("\n❌ Нужны права администратора!")
        print("Запустите программу от имени администратора")
        input("Нажмите Enter для выхода...")
        sys.exit(1)
        
    print("\n✅ Права администратора есть")
    
    # Порты для проверки
    ports = [9946, 18300, 25200]
    
    print("\n🔍 ПРОВЕРКА ПОРТОВ:")
    for port in ports:
        proc = find_process_using_port(port)
        if proc:
            print(f"⚠ Порт {port}: занят {proc.info['name']} (PID: {proc.info['pid']})")
        else:
            print(f"✅ Порт {port}: свободен")
            
    print("\n🔄 ОСВОБОЖДЕНИЕ ПОРТОВ:")
    all_freed = True
    for port in ports:
        if not release_port(port):
            all_freed = False
            
    if all_freed:
        print("\n✅ Все порты освобождены")
    else:
        print("\n⚠ Некоторые порты не удалось освободить")
        
    # Настройка брандмауэра
    configure_firewall()
    
    print("\n" + "=" * 60)
    print("ГОТОВО!")
    print("=" * 60)
    print("\nТеперь:")
    print("1. Закройте все окна мастер-сервера")
    print("2. Запустите мастер-сервер заново")
    print("3. Ошибка 'WinError 10013' должна исчезнуть")
    
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    run_as_admin()
    main()