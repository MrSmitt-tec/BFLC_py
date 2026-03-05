# ultimate_redirector.py
import socket
import threading
import time
import psutil
import sys
import os
from datetime import datetime

class UltimateRedirector:
    """Финальный редиректор для BF4 Server"""
    
    def __init__(self, target_process="bf4_Server_Final.exe"):
        self.target_process = target_process
        self.process_pid = None
        self.running = False
        self.proxies = {}
        
        # Мастер-сервер (локальный)
        self.master_host = "127.0.0.1"
        self.master_ports = {
            'blaze': 9946,
            'fesl': 18300,
            'game': 25200
        }
        
        # Список известных IP EA для перенаправления
        self.ea_ips = [
            '159.153.38.',  # Ваши IP из логов
            '159.153.51.',
            '159.153.64.',
            '159.153.92.',
            '159.153.124.',
            '204.244.',
            '208.76.',
            '34.246.'
        ]
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def find_process(self):
        """Поиск целевого процесса"""
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] and self.target_process.lower() in proc.info['name'].lower():
                    self.process_pid = proc.info['pid']
                    self.log(f"✅ Найден процесс {self.target_process} (PID: {self.process_pid})")
                    return True
            except:
                pass
        return False
        
    def is_ea_ip(self, ip):
        """Проверка, является ли IP адресом EA"""
        return any(ip.startswith(prefix) for prefix in self.ea_ips)
        
    def get_target_port(self, original_port):
        """Определение целевого порта на мастер-сервере"""
        # Маппинг портов на основе наблюдений
        if 10000 <= original_port <= 11000:
            return self.master_ports['blaze']  # Динамические порты -> Blaze
        elif 18000 <= original_port <= 19000:
            return self.master_ports['fesl']   # -> FESL
        elif 25000 <= original_port <= 26000:
            return self.master_ports['game']   # -> Game
        else:
            # По умолчанию пробуем Blaze
            return self.master_ports['blaze']
            
    def start_proxy(self, local_port, target_port):
        """Запуск прокси на локальном порту"""
        if local_port in self.proxies:
            return
            
        try:
            # Создаем прокси сокет
            proxy_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            proxy_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            proxy_socket.bind(('0.0.0.0', local_port))
            proxy_socket.listen(50)
            proxy_socket.settimeout(1)
            
            self.proxies[local_port] = {
                'socket': proxy_socket,
                'target_port': target_port,
                'connections': 0
            }
            
            self.log(f"  ✅ Прокси запущен: порт {local_port} -> {self.master_host}:{target_port}")
            
            # Запускаем обработчик в отдельном потоке
            thread = threading.Thread(target=self.proxy_loop, args=(local_port,))
            thread.daemon = True
            thread.start()
            
            return True
            
        except Exception as e:
            self.log(f"  ❌ Ошибка запуска прокси на порту {local_port}: {e}")
            return False
            
    def proxy_loop(self, local_port):
        """Цикл обработки прокси"""
        proxy_info = self.proxies.get(local_port)
        if not proxy_info:
            return
            
        proxy_socket = proxy_info['socket']
        target_port = proxy_info['target_port']
        
        while self.running:
            try:
                client_sock, addr = proxy_socket.accept()
                proxy_info['connections'] += 1
                
                self.log(f"  📡 Прокси {local_port}: подключение от {addr[0]}:{addr[1]}")
                
                # Обрабатываем подключение
                thread = threading.Thread(
                    target=self.handle_connection,
                    args=(client_sock, target_port)
                )
                thread.daemon = True
                thread.start()
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    self.log(f"  ⚠ Ошибка в прокси {local_port}: {e}")
                    
    def handle_connection(self, client_sock, target_port):
        """Обработка одного подключения"""
        server_sock = None
        try:
            # Подключаемся к мастер-серверу
            server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_sock.settimeout(5)
            server_sock.connect((self.master_host, target_port))
            
            self.log(f"    ✅ Подключено к мастер-серверу :{target_port}")
            
            # Создаем двунаправленный мост
            client_to_server = threading.Thread(
                target=self.forward,
                args=(client_sock, server_sock, "→")
            )
            server_to_client = threading.Thread(
                target=self.forward,
                args=(server_sock, client_sock, "←")
            )
            
            client_to_server.start()
            server_to_client.start()
            
            client_to_server.join()
            server_to_client.join()
            
        except Exception as e:
            self.log(f"    ❌ Ошибка подключения к мастер-серверу: {e}")
        finally:
            if server_sock:
                server_sock.close()
            client_sock.close()
            
    def forward(self, src, dst, direction):
        """Пересылка данных"""
        try:
            while True:
                data = src.recv(4096)
                if not data:
                    break
                dst.send(data)
                
                # Логируем первые пакеты для отладки
                if len(data) > 0:
                    hex_data = ' '.join(f'{b:02x}' for b in data[:20])
                    self.log(f"      {direction} {len(data)} байт: {hex_data}...")
                    
        except:
            pass
            
    def monitor_process(self):
        """Мониторинг процесса и создание прокси"""
        self.log("\n🔍 ЗАПУСК МОНИТОРИНГА ПРОЦЕССА")
        
        known_connections = set()
        
        while self.running:
            try:
                if not self.process_pid or not psutil.pid_exists(self.process_pid):
                    if not self.find_process():
                        time.sleep(2)
                        continue
                        
                proc = psutil.Process(self.process_pid)
                connections = proc.connections()
                
                for conn in connections:
                    if conn.raddr:
                        # Проверяем, не EA ли это
                        if self.is_ea_ip(conn.raddr.ip):
                            conn_str = f"{conn.raddr.ip}:{conn.raddr.port}"
                            
                            if conn_str not in known_connections:
                                known_connections.add(conn_str)
                                self.log(f"\n⚠ ОБНАРУЖЕНО ПОДКЛЮЧЕНИЕ К EA: {conn.raddr.ip}:{conn.raddr.port}")
                                
                                # Определяем целевой порт
                                target_port = self.get_target_port(conn.raddr.port)
                                
                                # Запускаем прокси на этом порту
                                self.start_proxy(conn.raddr.port, target_port)
                                
                time.sleep(2)
                
            except Exception as e:
                self.log(f"Ошибка мониторинга: {e}")
                time.sleep(5)
                
    def start(self):
        """Запуск редиректора"""
        self.log("=" * 60)
        self.log("ФИНАЛЬНЫЙ РЕДИРЕКТОР BF4")
        self.log("=" * 60)
        
        # Проверяем мастер-сервер
        self.log("\n🔍 Проверка мастер-сервера:")
        for name, port in self.master_ports.items():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('127.0.0.1', port))
                sock.close()
                
                if result == 0:
                    self.log(f"  ✅ {name} сервер доступен на порту {port}")
                else:
                    self.log(f"  ⚠ {name} сервер НЕ доступен на порту {port}")
            except:
                self.log(f"  ❌ Ошибка проверки {name} порта {port}")
                
        # Ищем процесс
        self.log("\n🔍 Поиск процесса...")
        if not self.find_process():
            self.log(f"⚠ Процесс {self.target_process} не найден. Ожидание...")
            
        self.running = True
        
        # Запускаем мониторинг
        monitor_thread = threading.Thread(target=self.monitor_process)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        self.log("\n✅ РЕДИРЕКТОР ЗАПУЩЕН")
        self.log("Нажмите Ctrl+C для остановки\n")
        
        try:
            while True:
                time.sleep(1)
                
                # Периодически показываем статистику
                if int(time.time()) % 30 == 0:
                    active = len([p for p in self.proxies.values() if p['connections'] > 0])
                    self.log(f"\n📊 Статистика: активно прокси: {len(self.proxies)}, подключений: {active}")
                    
        except KeyboardInterrupt:
            self.log("\n🛑 Остановка...")
            self.stop()
            
    def stop(self):
        """Остановка"""
        self.running = False
        for port, proxy in self.proxies.items():
            try:
                proxy['socket'].close()
                self.log(f"  Прокси на порту {port} остановлен")
            except:
                pass
        self.log("✅ Редиректор остановлен")

def check_admin():
    """Проверка прав администратора"""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if __name__ == "__main__":
    if not check_admin():
        print("⚠ Рекомендуется запуск от имени администратора")
        print("Некоторые функции могут не работать\n")
        
    redirector = UltimateRedirector()
    
    try:
        redirector.start()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        
    input("\nНажмите Enter для выхода...")