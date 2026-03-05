# custom_master_adapter.py
import socket
import threading
import time

class EAMasterAdapter:
    """Адаптер для перенаправления трафика с EA на локальный мастер-сервер"""
    
    def __init__(self, local_master_host="127.0.0.1", local_master_port=9946):
        self.local_master_host = local_master_host
        self.local_master_port = local_master_port
        self.running = False
        
        # Прокси для разных портов
        self.proxies = []
        
    def start_proxy(self, listen_port, target_port=None):
        """Запуск прокси на указанном порту"""
        if target_port is None:
            target_port = listen_port
            
        proxy = PortProxy(listen_port, self.local_master_host, target_port)
        self.proxies.append(proxy)
        proxy.start()
        print(f"✅ Прокси запущен: порт {listen_port} -> {self.local_master_host}:{target_port}")
        
    def start_all(self):
        """Запуск всех прокси"""
        print("=" * 60)
        print("ЗАПУСК АДАПТЕРА МАСТЕР-СЕРВЕРА")
        print("=" * 60)
        
        # Прокси для обнаруженного порта
        self.start_proxy(10033)  # Порт из вашего лога
        
        # Прокси для стандартных портов
        self.start_proxy(9946)   # Blaze
        self.start_proxy(18300)  # FESL
        self.start_proxy(25200)  # Game
        
        print("\n✅ Адаптер запущен. Нажмите Ctrl+C для остановки")
        
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_all()
            
    def stop_all(self):
        """Остановка всех прокси"""
        self.running = False
        for proxy in self.proxies:
            proxy.stop()
        print("\n✅ Адаптер остановлен")

class PortProxy(threading.Thread):
    """Простой TCP прокси"""
    
    def __init__(self, listen_port, target_host, target_port):
        threading.Thread.__init__(self, daemon=True)
        self.listen_port = listen_port
        self.target_host = target_host
        self.target_port = target_port
        self.running = False
        self.server_socket = None
        
    def run(self):
        self.running = True
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('0.0.0.0', self.listen_port))
            self.server_socket.listen(5)
            self.server_socket.settimeout(1)
            
            while self.running:
                try:
                    client_sock, addr = self.server_socket.accept()
                    # Создаем поток для обработки соединения
                    handler = ConnectionHandler(client_sock, self.target_host, self.target_port)
                    handler.start()
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        print(f"Ошибка в прокси {self.listen_port}: {e}")
                        
        except Exception as e:
            print(f"Не удалось запустить прокси на порту {self.listen_port}: {e}")
            
    def stop(self):
        self.running = False
        if self.server_socket:
            self.server_socket.close()

class ConnectionHandler(threading.Thread):
    """Обработчик одного соединения"""
    
    def __init__(self, client_sock, target_host, target_port):
        threading.Thread.__init__(self, daemon=True)
        self.client_sock = client_sock
        self.target_host = target_host
        self.target_port = target_port
        
    def run(self):
        try:
            # Подключаемся к целевому серверу
            target_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_sock.connect((self.target_host, self.target_port))
            
            # Двунаправленная передача данных
            client_to_target = threading.Thread(target=self.forward, args=(self.client_sock, target_sock))
            target_to_client = threading.Thread(target=self.forward, args=(target_sock, self.client_sock))
            
            client_to_target.start()
            target_to_client.start()
            
            client_to_target.join()
            target_to_client.join()
            
        except Exception as e:
            print(f"Ошибка обработки соединения: {e}")
        finally:
            self.client_sock.close()
            target_sock.close()
            
    def forward(self, source, destination):
        """Перенаправление данных"""
        try:
            while True:
                data = source.recv(4096)
                if not data:
                    break
                destination.send(data)
        except:
            pass

if __name__ == "__main__":
    adapter = EAMasterAdapter()
    adapter.start_all()