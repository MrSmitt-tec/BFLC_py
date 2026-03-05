# simple_fesl_test.py
import socket
import threading
import time
import sys

class SimpleFESLServer:
    """Простой FESL сервер для тестирования"""
    
    def __init__(self, port=18300):
        self.port = port
        self.running = False
        self.socket = None
        
    def start(self):
        """Запуск сервера"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('0.0.0.0', self.port))
            self.socket.listen(5)
            self.socket.settimeout(1)
            
            self.running = True
            print(f"✅ Простой FESL сервер запущен на порту {self.port}")
            
            while self.running:
                try:
                    client, addr = self.socket.accept()
                    print(f"\n📡 Подключение от {addr[0]}:{addr[1]}")
                    
                    # Обрабатываем в отдельном потоке
                    threading.Thread(target=self.handle_client, args=(client,), daemon=True).start()
                    
                except socket.timeout:
                    continue
                    
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False
        return True
        
    def handle_client(self, client_sock):
        """Обработка клиента"""
        try:
            # Читаем данные
            data = client_sock.recv(4096)
            if data:
                print(f"📦 Получено {len(data)} байт:")
                # Показываем первые 32 байта в hex
                hex_data = ' '.join(f'{b:02x}' for b in data[:32])
                print(f"   Hex: {hex_data}")
                
                # Пробуем декодировать как текст
                try:
                    text = data.decode('utf-8', errors='ignore')
                    if text.strip():
                        print(f"   Текст: {text[:100]}")
                except:
                    pass
                    
                # Отправляем простой ответ (Blaze-like)
                # Заголовок: компонент=1 (Auth), команда=1 (Login), msg_id=1, error=0
                response = bytes.fromhex('01000100000000000000000008000000')
                client_sock.send(response)
                print(f"✅ Отправлен ответ")
                
        except Exception as e:
            print(f"❌ Ошибка обработки: {e}")
        finally:
            client_sock.close()
            
    def stop(self):
        """Остановка сервера"""
        self.running = False
        if self.socket:
            self.socket.close()
        print(f"\n🛑 Сервер на порту {self.port} остановлен")

def check_port(port):
    """Проверка доступности порта"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result != 0

def main():
    print("=" * 60)
    print("ТЕСТОВЫЙ FESL СЕРВЕР")
    print("=" * 60)
    
    port = 18300
    
    # Проверяем, свободен ли порт
    if not check_port(port):
        print(f"⚠ Порт {port} уже используется!")
        print("Запустите fix_fesl_permissions.py для освобождения портов")
        input("\nНажмите Enter для выхода...")
        return
        
    # Запускаем сервер
    server = SimpleFESLServer(port)
    if server.start():
        print("\n" + "=" * 60)
        print("СЕРВЕР ЗАПУЩЕН")
        print("=" * 60)
        print("\nТеперь запустите bf4_Server_Final")
        print("Сюда будут выводиться все подключения")
        print("\nНажмите Ctrl+C для остановки\n")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n🛑 Остановка...")
            server.stop()
            
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    main()