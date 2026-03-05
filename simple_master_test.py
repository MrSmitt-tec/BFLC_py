# simple_master_test.py
import socket
import threading
import time

class SimpleTestServer:
    """Простейший тестовый сервер для проверки подключений"""
    
    def __init__(self, port):
        self.port = port
        self.running = False
        self.socket = None
        self.connections = 0
        
    def start(self):
        """Запуск сервера"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('0.0.0.0', self.port))
            self.socket.listen(5)
            self.socket.settimeout(1)
            
            self.running = True
            print(f"✅ Тестовый сервер запущен на порту {self.port}")
            
            while self.running:
                try:
                    client, addr = self.socket.accept()
                    self.connections += 1
                    print(f"\n📡 Подключение #{self.connections} от {addr[0]}:{addr[1]}")
                    
                    # Обрабатываем подключение в отдельном потоке
                    threading.Thread(target=self.handle_client, args=(client,), daemon=True).start()
                    
                except socket.timeout:
                    continue
                    
        except Exception as e:
            print(f"❌ Ошибка запуска сервера на порту {self.port}: {e}")
            
    def handle_client(self, client_sock):
        """Обработка клиента"""
        try:
            # Читаем данные
            data = client_sock.recv(4096)
            if data:
                print(f"   Получено {len(data)} байт")
                print(f"   Данные: {' '.join(f'{b:02x}' for b in data[:50])}")
                
                # Отправляем простой ответ
                response = b'\x01\x00\x00\x00' + b'HELLO'
                client_sock.send(response)
                print(f"   Отправлен ответ")
                
        except Exception as e:
            print(f"   Ошибка обработки: {e}")
        finally:
            client_sock.close()
            
    def stop(self):
        """Остановка сервера"""
        self.running = False
        if self.socket:
            self.socket.close()
        print(f"\n🛑 Тестовый сервер на порту {self.port} остановлен")
        print(f"📊 Всего подключений: {self.connections}")

def main():
    print("=" * 60)
    print("ТЕСТОВЫЙ МАСТЕР-СЕРВЕР")
    print("=" * 60)
    print("\nЗапускаем тестовые серверы на портах 9946, 18300, 25200")
    print("Это поможет проверить, доходят ли подключения от bf4_Server_Final\n")
    
    servers = []
    
    # Запускаем серверы на всех портах
    for port in [9946, 18300, 25200]:
        server = SimpleTestServer(port)
        thread = threading.Thread(target=server.start, daemon=True)
        thread.start()
        servers.append(server)
        time.sleep(0.5)  # Небольшая пауза между запусками
        
    print("\n" + "=" * 60)
    print("✅ ТЕСТОВЫЕ СЕРВЕРЫ ЗАПУЩЕНЫ")
    print("=" * 60)
    print("\nТеперь запустите bf4_Server_Final и смотрите сюда")
    print("Должны появиться сообщения о подключениях")
    print("\nНажмите Ctrl+C для остановки\n")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n🛑 Останавливаем тестовые серверы...")
        for server in servers:
            server.stop()
            
    print("\n✅ Готово")

if __name__ == "__main__":
    main()