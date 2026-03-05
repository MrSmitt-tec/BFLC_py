# check_master_server.py
import socket
import psutil
import subprocess
import sys

def check_processes():
    """Проверка запущенных процессов Python (возможно ваш мастер-сервер)"""
    print("\n🔍 ПРОВЕРКА ПРОЦЕССОВ PYTHON:")
    print("-" * 50)
    
    found = False
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if 'python' in proc.info['name'].lower():
                cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
                if 'master' in cmdline.lower() or 'blaze' in cmdline.lower() or 'server' in cmdline.lower():
                    print(f"✅ Найден процесс: {proc.info['name']} (PID: {proc.info['pid']})")
                    print(f"   Команда: {cmdline[:100]}")
                    found = True
        except:
            pass
            
    if not found:
        print("❌ Не найдено процессов мастер-сервера")
        print("   Убедитесь, что ваш мастер-сервер запущен")

def check_listening_ports():
    """Проверка слушающих портов"""
    print("\n🔍 ПРОВЕРКА СЛУШАЮЩИХ ПОРТОВ:")
    print("-" * 50)
    
    # Порты, которые должен слушать мастер-сервер
    expected_ports = [9946, 18300, 25200]
    
    try:
        # Используем netstat для получения информации
        result = subprocess.run(['netstat', '-an'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        listening = []
        for line in lines:
            if 'LISTENING' in line:
                for port in expected_ports:
                    if f':{port}' in line:
                        listening.append(port)
                        print(f"✅ Порт {port} слушается: {line.strip()}")
                        
        for port in expected_ports:
            if port not in listening:
                print(f"❌ Порт {port} НЕ слушается")
                
    except Exception as e:
        print(f"Ошибка при проверке портов: {e}")

def test_connection(port, host='127.0.0.1'):
    """Тестирование TCP подключения к порту"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            return True, "порт открыт"
        else:
            return False, f"код ошибки {result}"
    except Exception as e:
        return False, str(e)

def detailed_port_test(port):
    """Детальное тестирование порта"""
    print(f"\n📡 ТЕСТИРОВАНИЕ ПОРТА {port}:")
    print("-" * 30)
    
    # Тест 1: локальное подключение
    available, msg = test_connection(port, '127.0.0.1')
    print(f"  Локально (127.0.0.1): {'✅' if available else '❌'} {msg}")
    
    # Тест 2: подключение к localhost
    available, msg = test_connection(port, 'localhost')
    print(f"  localhost: {'✅' if available else '❌'} {msg}")
    
    # Тест 3: подключение к 0.0.0.0
    available, msg = test_connection(port, '0.0.0.0')
    print(f"  0.0.0.0: {'✅' if available else '❌'} {msg}")
    
    # Если порт открыт, пробуем отправить тестовые данные
    if test_connection(port, '127.0.0.1')[0]:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            sock.connect(('127.0.0.1', port))
            
            # Отправляем разные тестовые пакеты
            test_packets = [
                (b'\x00' * 16, "Пустой заголовок"),
                (b'\x01\x00\x00\x00' + b'\x00' * 12, "Blaze приветствие"),
                (b'HELLO', "Текстовое приветствие"),
            ]
            
            for data, desc in test_packets:
                try:
                    sock.send(data)
                    response = sock.recv(1024)
                    if response:
                        print(f"  ✅ Ответ на {desc}: {len(response)} байт")
                        print(f"     Первые байты: {' '.join(f'{b:02x}' for b in response[:20])}")
                    else:
                        print(f"  ⚠ {desc}: нет ответа")
                except:
                    print(f"  ⚠ {desc}: ошибка при отправке")
                    
            sock.close()
        except Exception as e:
            print(f"  ❌ Не удалось подключиться для теста: {e}")

def check_firewall():
    """Проверка правил брандмауэра"""
    print("\n🔒 ПРОВЕРКА БРАНДМАУЭРА:")
    print("-" * 50)
    
    try:
        result = subprocess.run(['netsh', 'advfirewall', 'firewall', 'show', 'rule', 'name=all'],
                              capture_output=True, text=True)
        lines = result.stdout.split('\n')
        
        python_rules = []
        for line in lines:
            if 'python' in line.lower() or '9946' in line or '18300' in line:
                python_rules.append(line.strip())
                
        if python_rules:
            print("Найдены правила для Python/портов:")
            for rule in python_rules[:10]:
                print(f"  {rule}")
        else:
            print("✅ Нет блокирующих правил для Python")
            
    except Exception as e:
        print(f"Ошибка при проверке брандмауэра: {e}")

def main():
    print("=" * 60)
    print("ДИАГНОСТИКА МАСТЕР-СЕРВЕРА")
    print("=" * 60)
    
    # 1. Проверка процессов
    check_processes()
    
    # 2. Проверка слушающих портов
    check_listening_ports()
    
    # 3. Детальное тестирование каждого порта
    print("\n🔬 ДЕТАЛЬНОЕ ТЕСТИРОВАНИЕ ПОРТОВ:")
    for port in [9946, 18300, 25200]:
        detailed_port_test(port)
        
    # 4. Проверка брандмауэра
    check_firewall()
    
    # 5. Итоговые рекомендации
    print("\n" + "=" * 60)
    print("РЕКОМЕНДАЦИИ:")
    print("=" * 60)
    
    # Проверяем, есть ли вообще открытые порты
    any_open = False
    for port in [9946, 18300, 25200]:
        if test_connection(port, '127.0.0.1')[0]:
            any_open = True
            break
            
    if not any_open:
        print("\n❌ НИ ОДИН ПОРТ МАСТЕР-СЕРВЕРА НЕ ОТКРЫТ!")
        print("\nВозможные причины:")
        print("1. Мастер-сервер не запущен")
        print("2. Мастер-сервер запущен с ошибкой (посмотрите консоль)")
        print("3. Мастер-сервер слушает другие порты")
        print("\nПроверьте:")
        print("- Откройте консоль, где запущен мастер-сервер")
        print("- Посмотрите, нет ли там ошибок")
        print("- Убедитесь, что мастер-сервер действительно запускает сокеты")
    else:
        print("\n✅ Как минимум один порт открыт, но сервер не отвечает на запросы")
        print("\nВозможные причины:")
        print("1. Мастер-сервер требует специальный протокол для первого подключения")
        print("2. Мастер-сервер ожидает специфические данные")
        print("3. Мастер-сервер не полностью реализован")
        
    print("\n" + "=" * 60)

if __name__ == "__main__":
    # Проверяем наличие psutil
    try:
        import psutil
    except ImportError:
        print("Устанавливаем psutil...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
        import psutil
        
    main()
    input("\nНажмите Enter для выхода...")