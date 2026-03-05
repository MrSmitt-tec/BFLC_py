# smart_redirector_v2.py
import psutil
import socket
import threading
import time
import sys
from datetime import datetime

class SmartRedirector:
    """Умный редиректор с автоматическим определением и маппингом портов"""
    
    def __init__(self, process_name="bf4_Server_Final.exe"):
        self.process_name = process_name
        self.process_pid = None
        self.running = False
        self.proxies = []
        self.detected_ports = set()
        
        # Маппинг портов (какой порт на какой перенаправлять)
        # Основан на анализе протоколов BF4
        self.port_mapping = {
            # Диапазон динамических портов -> вероятный сервис
            (10000, 11000): 9946,   # Вероятно Blaze
            (10000, 11000): 18300,  # Или FESL
        }
        
        # Статистика
        self.stats = {
            'connections': 0,
            'bytes_sent': 0,
            'bytes_received': 0,
            'start_time': datetime.now()
        }
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def find_process(self):
        """Поиск процесса"""
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] and self.process_name.lower() in proc.info['name'].lower():
                    self.process_pid = proc.info['pid']
                    self.log(f"✅ Процесс найден: {self.process_name} (PID: {self.process_pid})")
                    return True
            except:
                pass
        return False
        
    def detect_ports(self):
        """Детектирование портов, которые использует процесс"""
        if not self.process_pid:
            return set()
            
        ports = set()
        try:
            proc = psutil.Process(self.process_pid)
            # Используем net_connections вместо connections (из-за deprecation)
            for conn in proc.net_connections():
                if conn.raddr:
                    ports.add(conn.raddr.port)
                    self.log(f"📡 Обнаружено соединение: {conn.raddr.ip}:{conn.raddr.port}")
        except Exception as e:
            self.log(f"⚠ Ошибка при детекте портов: {e}")
            
        return ports
        
    def determine_target_port(self, source_port):
        """Определение целевого порта на мастер-сервере"""
        
        # Стандартные порты сервисов BF4
        service_ports = {
            'blaze': 9946,
            'fesl': 18300,
            'game': 25200,
            'voice': 42100,
            'stats': 17480
        }
        
        # Анализируем порт и определяем, куда перенаправлять
        if 10000 <= source_port <= 11000:
            # Динамический диапазон - пробуем последовательно
            # Сначала Blaze, потом FESL
            self.log(f"  🔄 Порт {source_port} в динамическом диапазоне")
            return service_ports['blaze']  # Сначала пробуем Blaze
            
        elif 18000 <= source_port <= 19000:
            return service_ports['fesl']
        elif 25000 <= source_port <= 26000:
            return service_ports['game']
        else:
            # По умолчанию пробуем Blaze
            return service_ports['blaze']
            
    def start_proxy_with_mapping(self, remote_port):
        """Запуск прокси с маппингом портов"""
        
        target_port = self.determine_target_port(remote_port)
        
        self.log(f"\n🔧 Настройка прокси: порт {remote_port} -> 127.0.0.1:{target_port}")
        
        try:
            # Создаем прокси сокет
            proxy_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            proxy_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            proxy_socket.bind(('0.0.0.0', remote_port))
            proxy_socket.listen(50)
            proxy_socket.settimeout(1)
            
            def handle_client(client_sock, client_addr):
                """Обработка клиентского подключения"""
                self.stats['connections'] += 1
                self.log(f"  📞 Подключение от {client_addr[0]}:{client_addr[1]} к порту {remote_port}")
                
                # Подключаемся к мастер-серверу
                server_sock = None
                try:
                    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    server_sock.settimeout(5)
                    server_sock.connect(('127.0.0.1', target_port))
                    
                    self.log(f"    ✅ Подключено к мастер-серверу :{target_port}")
                    
                    # Создаем двунаправленный мост
                    client_to_server = threading.Thread(
                        target=self.forward_data,
                        args=(client_sock, server_sock, "→")
                    )
                    server_to_client = threading.Thread(
                        target=self.forward_data,
                        args=(server_sock, client_sock, "←")
                    )
                    
                    client_to_server.start()
                    server_to_client.start()
                    
                    # Ждем завершения
                    client_to_server.join()
                    server_to_client.join()
                    
                except Exception as e:
                    self.log(f"    ❌ Ошибка подключения к мастер-серверу: {e}")
                finally:
                    if server_sock:
                        server_sock.close()
                    client_sock.close()
                    
            def forward_data(src, dst, direction):
                """Пересылка данных между сокетами"""
                try:
                    while True:
                        data = src.recv(4096)
                        if not data:
                            break
                        dst.send(data)
                        
                        # Статистика
                        if direction == "→":
                            self.stats['bytes_sent'] += len(data)
                        else:
                            self.stats['bytes_received'] += len(data)
                            
                        # Логируем первые пакеты для отладки
                        if self.stats['connections'] < 5 and len(data) > 0:
                            hex_data = ' '.join(f'{b:02x}' for b in data[:20])
                            self.log(f"      {direction} Данные ({len(data)} bytes): {hex_data}...")
                            
                except Exception as e:
                    pass
                    
            def proxy_loop():
                """Основной цикл прокси"""
                self.log(f"  ✅ Прокси запущен: 0.0.0.0:{remote_port} → 127.0.0.1:{target_port}")
                
                while self.running:
                    try:
                        client_sock, client_addr = proxy_socket.accept()
                        # Обрабатываем каждое подключение в отдельном потоке
                        client_thread = threading.Thread(
                            target=handle_client,
                            args=(client_sock, client_addr),
                            daemon=True
                        )
                        client_thread.start()
                    except socket.timeout:
                        continue
                    except Exception as e:
                        if self.running:
                            self.log(f"  ⚠ Ошибка в прокси: {e}")
                            
            # Запускаем прокси в отдельном потоке
            proxy_thread = threading.Thread(target=proxy_loop, daemon=True)
            proxy_thread.start()
            
            # Сохраняем для остановки
            self.proxies.append({
                'socket': proxy_socket,
                'thread': proxy_thread,
                'remote_port': remote_port,
                'target_port': target_port
            })
            
            return True
            
        except Exception as e:
            self.log(f"  ❌ Не удалось запустить прокси на порту {remote_port}: {e}")
            return False
            
    def check_master_server(self):
        """Проверка доступности мастер-сервера"""
        self.log("\n🔍 Проверка мастер-сервера...")
        
        ports_to_check = [9946, 18300, 25200]
        available = False
        
        for port in ports_to_check:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('127.0.0.1', port))
                sock.close()
                
                if result == 0:
                    self.log(f"  ✅ Мастер-сервер доступен на порту {port}")
                    available = True
                else:
                    self.log(f"  ⚠ Мастер-сервер НЕ доступен на порту {port}")
            except:
                self.log(f"  ❌ Ошибка проверки порта {port}")
                
        if not available:
            self.log("\n❌ ВНИМАНИЕ: Мастер-сервер не отвечает ни на одном порту!")
            self.log("   Убедитесь, что ваш мастер-сервер запущен и слушает порты 9946, 18300, 25200")
            
        return available
        
    def run(self):
        """Запуск редиректора"""
        self.log("=" * 60)
        self.log("SMART REDIRECTOR V2 - С МАППИНГОМ ПОРТОВ")
        self.log("=" * 60)
        
        # Проверяем мастер-сервер
        self.check_master_server()
        
        # Ищем процесс
        self.log(f"\n🔍 Поиск процесса {self.process_name}...")
        while not self.find_process():
            time.sleep(2)
            
        # Даем время на установку соединений
        self.log("\n⏳ Ожидание соединений (10 секунд)...")
        time.sleep(10)
        
        # Детектируем порты
        self.detected_ports = self.detect_ports()
        
        if self.detected_ports:
            self.log(f"\n🔧 Обнаруженные порты: {sorted(self.detected_ports)}")
            
            # Запускаем прокси для каждого порта
            self.running = True
            success_count = 0
            
            for port in sorted(self.detected_ports):
                if self.start_proxy_with_mapping(port):
                    success_count += 1
                    
            if success_count > 0:
                self.log(f"\n✅ Запущено прокси: {success_count}")
                self.log("\n📊 Статистика будет обновляться каждые 10 секунд")
                self.log("Нажмите Ctrl+C для остановки\n")
                
                # Периодический вывод статистики
                try:
                    while self.running:
                        time.sleep(10)
                        elapsed = (datetime.now() - self.stats['start_time']).seconds
                        self.log(f"\n📊 Статистика:")
                        self.log(f"   Подключений: {self.stats['connections']}")
                        self.log(f"   Отправлено: {self.stats['bytes_sent']/1024:.1f} KB")
                        self.log(f"   Получено: {self.stats['bytes_received']/1024:.1f} KB")
                        self.log(f"   Время работы: {elapsed} сек")
                        
                except KeyboardInterrupt:
                    self.log("\n\n🛑 Остановка по запросу...")
            else:
                self.log("\n❌ Не удалось запустить ни одного прокси")
        else:
            self.log("\n❌ Не обнаружено портов для перенаправления")
            self.log("   Возможно, сервер не пытается установить соединения")
            
        self.stop()
        
    def stop(self):
        """Остановка всех прокси"""
        self.running = False
        for proxy in self.proxies:
            try:
                proxy['socket'].close()
            except:
                pass
        self.log("✅ Все прокси остановлены")

if __name__ == "__main__":
    redirector = SmartRedirector()
    try:
        redirector.run()
    except KeyboardInterrupt:
        redirector.stop()
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nНажмите Enter для выхода...")
        input()