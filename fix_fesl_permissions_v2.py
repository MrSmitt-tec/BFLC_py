# fix_fesl_permissions_v2.py
import subprocess
import socket
import psutil
import sys
import ctypes
import time

def run_as_admin():
    """Запуск от имени администратора"""
    if ctypes.windll.shell32.IsUserAnAdmin():
        return True
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

def find_process_using_port(port):
    """Поиск процесса, использующего порт (исправленная версия)"""
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            # Получаем соединения для каждого процесса отдельно
            connections = proc.connections()
            for conn in connections:
                if conn.laddr and conn.laddr.port == port:
                    return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        except Exception as e:
            # Игнорируем другие ошибки
            continue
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

def get_processes_using_ports():
    """Получение списка процессов, использующих нужные порты"""
    ports = [9946, 18300, 25200]
    result = {}
    
    for port in ports:
        result[port] = None
        # Используем netstat для поиска
        try:
            output = subprocess.check_output(f'netstat -ano | findstr :{port}', 
                                            shell=True, text=True)
            lines = output.strip().split('\n')
            for line in lines:
                if 'LISTENING' in line:
                    parts = line.split()
                    pid = parts[-1]
                    try:
                        proc = psutil.Process(int(pid))
                        result[port] = {
                            'pid': pid,
                            'name': proc.name(),
                            'exe': proc.exe()
                        }
                    except:
                        result[port] = {
                            'pid': pid,
                            'name': 'Unknown',
                            'exe': 'N/A'
                        }
                    break
        except:
            pass
            
    return result

def release_port_via_netstat(port):
    """Освобождение порта через netstat и taskkill"""
    print(f"  Используем netstat для поиска процессов на порту {port}...")
    
    try:
        # Ищем процесс через netstat
        result = subprocess.run(f'netstat -ano | findstr :{port}', 
                              shell=True, capture_output=True, text=True)
        lines = result.stdout.strip().split('\n')
        
        for line in lines:
            if 'LISTENING' in line:
                parts = line.split()
                pid = parts[-1]
                print(f"  Найден процесс с PID: {pid}")
                
                # Пробуем получить имя процесса
                try:
                    proc = psutil.Process(int(pid))
                    print(f"  Имя процесса: {proc.name()}")
                except:
                    pass
                    
                # Завершаем процесс
                kill_result = subprocess.run(f'taskkill /F /PID {pid}', 
                                           shell=True, capture_output=True, text=True)
                if kill_result.returncode == 0:
                    print(f"  ✅ Процесс {pid} завершен")
                    time.sleep(1)
                    return True
                else:
                    print(f"  ❌ Ошибка: {kill_result.stderr}")
                    
    except Exception as e:
        print(f"  ❌ Ошибка: {e}")
        
    return False

def release_port(port):
    """Освобождение порта"""
    print(f"\n🔧 Обработка порта {port}...")
    
    # Проверяем, свободен ли порт
    if check_port_availability(port):
        print(f"✅ Порт {port} уже свободен")
        return True
        
    # Сначала пробуем найти процесс через psutil
    proc = find_process_using_port(port)
    if proc:
        print(f"⚠ Порт {port} занят процессом: {proc.info['name']} (PID: {proc.info['pid']})")
        
        try:
            proc.terminate()
            time.sleep(2)
            if check_port_availability(port):
                print(f"✅ Порт освобожден")
                return True
        except:
            pass
            
    # Если не получилось, используем netstat
    return release_port_via_netstat(port)

def configure_firewall():
    """Настройка брандмауэра для портов"""
    print("\n🔧 Настройка брандмауэра...")
    
    ports = [9946, 18300, 25200]
    
    for port in ports:
        # Удаляем старые правила
        subprocess.run(f'netsh advfirewall firewall delete rule name="BF4 Server Port {port}"', 
                      shell=True, capture_output=True)
        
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
    print("ИСПРАВЛЕНИЕ ПРАВ ДОСТУПА ДЛЯ FESL СЕРВЕРА v2")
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
    
    print("\n🔍 ПРОВЕРКА ПОРТОВ ЧЕРЕЗ NETSTAT:")
    processes = get_processes_using_ports()
    
    for port in ports:
        if processes[port]:
            print(f"⚠ Порт {port}: занят процессом {processes[port]['name']} (PID: {processes[port]['pid']})")
        else:
            # Дополнительно проверяем через socket
            if not check_port_availability(port):
                print(f"⚠ Порт {port}: занят неизвестным процессом")
            else:
                print(f"✅ Порт {port}: свободен")
    
    print("\n🔄 ОСВОБОЖДЕНИЕ ПОРТОВ:")
    all_freed = True
    
    for port in ports:
        if not check_port_availability(port):
            print(f"\nПорт {port} занят, пробуем освободить...")
            if release_port(port):
                print(f"✅ Порт {port} освобожден")
            else:
                print(f"❌ Не удалось освободить порт {port}")
                all_freed = False
        else:
            print(f"✅ Порт {port} уже свободен")
    
    # Настройка брандмауэра
    configure_firewall()
    
    # Финальная проверка
    print("\n🔍 ФИНАЛЬНАЯ ПРОВЕРКА:")
    all_available = True
    for port in ports:
        if check_port_availability(port):
            print(f"✅ Порт {port}: свободен")
        else:
            print(f"❌ Порт {port}: все еще занят")
            all_available = False
            
    if all_available:
        print("\n✅ ВСЕ ПОРТЫ СВОБОДНЫ!")
    else:
        print("\n⚠ НЕКОТОРЫЕ ПОРТЫ ВСЕ ЕЩЕ ЗАНЯТЫ")
        print("Возможно, нужно перезагрузить компьютер")
    
    print("\n" + "=" * 60)
    print("ГОТОВО!")
    print("=" * 60)
    print("\nТеперь:")
    print("1. Закройте все окна мастер-сервера")
    print("2. Запустите мастер-сервер заново")
    print("3. Ошибка 'WinError 10013' должна исчезнуть")
    
    # Создаем bat файл для быстрого запуска
    with open("start_clean_servers.bat", "w") as f:
        f.write("""@echo off
title Clean Server Start
color 0A

echo Очистка портов...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :9946') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :18300') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :25200') do taskkill /F /PID %%a 2>nul

timeout /t 2 /nobreak >nul

echo Запуск мастер-серверов...
start "Blaze Server" python blaze_server.py
timeout /t 2 /nobreak >nul
start "FESL Server" python fesl_server.py

echo Готово!
pause
""")
    print("\n✅ Создан файл start_clean_servers.bat для быстрого запуска")
    
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    run_as_admin()
    main()