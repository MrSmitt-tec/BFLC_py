# test_master_connection.py
import socket
import threading
import time

def test_port(port, host='127.0.0.1'):
    """Тестирование порта мастер-сервера"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"✅ Порт {port} доступен")
            return True
        else:
            print(f"❌ Порт {port} недоступен (код: {result})")
            return False
    except Exception as e:
        print(f"❌ Ошибка при проверке порта {port}: {e}")
        return False

def test_master_server_response(port):
    """Тестирование ответа мастер-сервера"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect(('127.0.0.1', port))
        
        # Отправляем тестовый пакет (просто приветствие)
        test_data = b'\x00' * 16  # Пустой заголовок
        sock.send(test_data)
        
        # Ждем ответ
        response = sock.recv(4096)
        if response:
            print(f"✅ Мастер-сервер на порту {port} ответил ({len(response)} bytes)")
            print(f"   Первые байты: {' '.join(f'{b:02x}' for b in response[:20])}")
        else:
            print(f"⚠ Мастер-сервер на порту {port} не ответил")
            
        sock.close()
        return True
    except Exception as e:
        print(f"❌ Ошибка при тестировании порта {port}: {e}")
        return False

def main():
    print("=" * 60)
    print("ТЕСТЕР ПОДКЛЮЧЕНИЯ К МАСТЕР-СЕРВЕРУ")
    print("=" * 60)
    
    # Порты для тестирования
    ports = [9946, 18300, 25200]
    
    print("\n1. Проверка доступности портов:")
    available_ports = []
    for port in ports:
        if test_port(port):
            available_ports.append(port)
            
    if available_ports:
        print(f"\n2. Тестирование ответа мастер-сервера:")
        for port in available_ports:
            test_master_server_response(port)
    else:
        print("\n❌ Нет доступных портов мастер-сервера!")
        print("\nВозможные причины:")
        print("1. Мастер-сервер не запущен")
        print("2. Мастер-сервер слушает другие порты")
        print("3. Брандмауэр блокирует подключения")
        
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()