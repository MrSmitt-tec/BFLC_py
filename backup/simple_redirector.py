# simple_redirector.py
import psutil
import socket
import threading
import time
import sys

class SimpleRedirector:
    """Простой редиректор без лишних сложностей"""
    
    def __init__(self, process_name="bf4_Server_Final.exe"):
        self.process_name = process_name
        self.process_pid = None
        self.running = False
        self.proxies = []
        
    def find_process(self):
        """Поиск процесса"""
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] and self.process_name.lower() in proc.info['name'].lower():
                self.process_pid = proc.info['pid']
                print(f"✅ Процесс найден: PID {self.process_pid}")
                return True
        return False
        
    def get_remote_ports(self):
        """Получение списка удаленных портов"""
        if not self.process_pid:
            return set()
            
        ports = set()
        try:
            proc = psutil.Process(self.process_pid)
            for conn in proc.connections():
                if conn.raddr:
                    ports.add(conn.raddr.port)
                    print(f"📡 Обнаружен порт: {conn.raddr.port}")
        except:
            pass
        return ports
        
    def start_proxy(self, remote_port):
        """Запуск прокси для порта"""
        try:
            # Создаем прокси сокет
            proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            proxy.bind(('0.0.0.0', remote_port))
            proxy.listen(5)
            
            def handle_connection(client_sock, addr):
                print(f"  ↪ Подключение от {addr}")
                # Подключаемся к локальному серверу
                server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                try:
                    server.connect(('127.0.0.1', remote_port))
                    
                    # Пересылаем данные
                    threading.Thread(target=forward, args=(client_sock, server)).start()
                    threading.Thread(target=forward, args=(server, client_sock)).start()
                except:
                    client_sock.close()
                    
            def forward(src, dst):
                try:
                    while True:
                        data = src.recv(4096)
                        if not data:
                            break
                        dst.send(data)
                except:
                    pass
                    
            def proxy_loop():
                while self.running:
                    try:
                        client, addr = proxy.accept()
                        threading.Thread(target=handle_connection, args=(client, addr)).start()
                    except:
                        pass
                        
            thread = threading.Thread(target=proxy_loop, daemon=True)
            thread.start()
            self.proxies.append(proxy)
            print(f"  ✅ Прокси на порту {remote_port} запущен")
            
        except Exception as e:
            print(f"  ❌ Ошибка на порту {remote_port}: {e}")
            
    def run(self):
        """Запуск"""
        print("=" * 50)
        print("SIMPLE BF4 REDIRECTOR")
        print("=" * 50)
        
        # Ждем процесс
        print(f"Ожидание процесса {self.process_name}...")
        while not self.find_process():
            time.sleep(2)
            
        # Даем время на установку соединений
        print("Ожидание соединений (5 секунд)...")
        time.sleep(5)
        
        # Получаем порты
        ports = self.get_remote_ports()
        
        if ports:
            print(f"\n🔧 Запуск прокси для портов: {sorted(ports)}")
            self.running = True
            
            for port in ports:
                self.start_proxy(port)
                
            print(f"\n✅ Прокси запущены. Нажмите Ctrl+C для остановки")
            
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n🛑 Остановка...")
        else:
            print("❌ Нет обнаруженных портов")
            
        self.running = False

if __name__ == "__main__":
    redirector = SimpleRedirector()
    try:
        redirector.run()
    except KeyboardInterrupt:
        print("\n🛑 Программа остановлена")