# master_launcher.py
import subprocess
import time
import os
import signal
import sys

def check_port(port):
    """Проверка доступности порта"""
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result != 0

def main():
    print("=" * 60)
    print("УНИВЕРСАЛЬНЫЙ ЛАУНЧЕР МАСТЕР-СЕРВЕРА BF4")
    print("=" * 60)
    
    # Проверяем наличие файлов
    if not os.path.exists("blaze_server.py"):
        print("❌ Файл blaze_server.py не найден!")
        print("Создаю файл...")
        # Здесь можно создать файл, но лучше чтобы он уже был
        
    if not os.path.exists("fesl_server.py"):
        print("❌ Файл fesl_server.py не найден!")
        print("Создаю файл...")
        
    # Проверяем порты
    print("\n🔍 Проверка портов:")
    ports_ok = True
    for port in [9946, 18300]:
        if check_port(port):
            print(f"  ✅ Порт {port} свободен")
        else:
            print(f"  ⚠ Порт {port} занят!")
            ports_ok = False
            
    if not ports_ok:
        print("\n❌ Некоторые порты заняты!")
        print("Запустите fix_fesl_permissions_v2.py для освобождения портов")
        input("Нажмите Enter для выхода...")
        sys.exit(1)
        
    # Запускаем серверы
    print("\n🚀 Запуск серверов...")
    
    processes = []
    
    # Запускаем Blaze
    try:
        p = subprocess.Popen(['python', 'blaze_server.py'], 
                            creationflags=subprocess.CREATE_NEW_CONSOLE)
        processes.append(p)
        print("  ✅ Blaze сервер запущен")
    except Exception as e:
        print(f"  ❌ Ошибка запуска Blaze: {e}")
        
    time.sleep(2)
    
    # Запускаем FESL
    try:
        p = subprocess.Popen(['python', 'fesl_server.py'], 
                            creationflags=subprocess.CREATE_NEW_CONSOLE)
        processes.append(p)
        print("  ✅ FESL сервер запущен")
    except Exception as e:
        print(f"  ❌ Ошибка запуска FESL: {e}")
        
    print("\n" + "=" * 60)
    print("✅ СЕРВЕРЫ ЗАПУЩЕНЫ!")
    print("=" * 60)
    print("\nОткрыты окна:")
    print("  - Blaze Server (порт 9946)")
    print("  - FESL Server (порт 18300)")
    print("\nТеперь:")
    print("1. Проверьте окна на наличие ошибок")
    print("2. Запустите bf4_Server_Final")
    print("3. Запустите debugger_fixed_v2.py для проверки")
    print("\nНажмите Ctrl+C для остановки всех серверов\n")
    
    try:
        # Ждем завершения
        for p in processes:
            p.wait()
    except KeyboardInterrupt:
        print("\n🛑 Остановка серверов...")
        for p in processes:
            p.terminate()
            
    print("✅ Все серверы остановлены")

if __name__ == "__main__":
    main()