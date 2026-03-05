# manual_test.py
import socket
import subprocess
import sys

def test_port(port, host='127.0.0.1'):
    """Тестирование порта"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"✓ Порт {port} доступен")
            return True
        else:
            print(f"✗ Порт {port} недоступен (код: {result})")
            return False
    except Exception as e:
        print(f"✗ Ошибка при проверке порта {port}: {e}")
        return False

def check_process(process_name):
    """Проверка наличия процесса"""
    try:
        import psutil
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and process_name.lower() in proc.info['name'].lower():
                print(f"✓ Процесс {proc.info['name']} найден")
                return True
        print(f"✗ Процесс {process_name} не найден")
        return False
    except:
        print("psutil не установлен")
        return False

def main():
    print("=" * 50)
    print("Ручной тест соединений BF4")
    print("=" * 50)
    
    # Проверяем процесс
    print("\n1. Проверка процесса:")
    check_process("bf4_Server_Final.exe")
    
    # Проверяем порты
    print("\n2. Проверка портов:")
    ports = [9946, 18300, 25200, 36500]
    for port in ports:
        test_port(port)
        
    # Проверяем netstat
    print("\n3. Информация netstat:")
    try:
        result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        found = 0
        for line in lines:
            if '18300' in line or '9946' in line or '25200' in line:
                print(f"  {line.strip()}")
                found += 1
                
        if found == 0:
            print("  Нет соединений на этих портах")
    except Exception as e:
        print(f"  Ошибка: {e}")
        
    print("\n" + "=" * 50)
    print("Тест завершен")
    
if __name__ == "__main__":
    main()