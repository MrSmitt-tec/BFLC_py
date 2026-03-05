# smart_redirector.py
import psutil
import socket
import threading
import time
import subprocess
import re
from datetime import datetime

class SmartRedirector:
    """Умный редиректор, который анализирует трафик в реальном времени"""
    
    def __init__(self, target_process="bf4_Server_Final.exe"):
        self.target_process = target_process
        self.process_pid = None
        self.running = False
        self.caught_connections = []
        
        # Известные серверы EA
        self.ea_servers = {
            'blaze': {
                'domains': ['blaze.battlefield.com', 'blaze-dlc.ea.com'],
                'ports': [9946, 9947]
            },
            'fesl': {
                'domains': ['fesl.battlefield.com', 'bf4.fesl.ea.com'],
                'ports': [18300, 18301]
            },
            'gos': {
                'domains': ['gosredirector.ea.com', 'gosgvaprod-1.ea.com'],
                'ports': [17480, 17481]
            },
            'voice': {
                'domains': ['voice.battlefield.com', 'voice.ea.com'],
                'ports': [42100, 42101]
            }
        }
        
    def find_process(self):
        """Поиск процесса"""
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] and self.target_process.lower() in proc.info['name'].lower():
                    self.process_pid = proc.info['pid']
                    print(f"✅ Найден процесс {self.target_process} (PID: {self.process_pid})")
                    return True
            except:
                pass
        return False
        
    def monitor_connections(self):
        """Мониторинг соединений процесса"""
        print(f"\n🔍 Мониторинг соединений процесса {self.target_process}...")
        print("Нажмите Ctrl+C для остановки\n")
        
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
                        conn_str = f"{conn.raddr.ip}:{conn.raddr.port}"
                        
                        if conn_str not in known_connections:
                            known_connections.add(conn_str)
                            
                            # Проверяем, не EA ли это
                            if self.is_ea_server(conn.raddr.ip):
                                print(f"⚠ ПЕРЕХВАЧЕНО: {conn.laddr.ip}:{conn.laddr.port} -> {conn.raddr.ip}:{conn.raddr.port} [EA]")
                                self.caught_connections.append({
                                    'local': f"{conn.laddr.ip}:{conn.laddr.port}",
                                    'remote': f"{conn.raddr.ip}:{conn.raddr.port}",
                                    'remote_ip': conn.raddr.ip,
                                    'remote_port': conn.raddr.port,
                                    'timestamp': datetime.now()
                                })
                            else:
                                print(f"📡 Обнаружено: {conn.laddr.ip}:{conn.laddr.port} -> {conn.raddr.ip}:{conn.raddr.port}")
                                
                time.sleep(1)
                
            except psutil.NoSuchProcess:
                print(f"❌ Процесс {self.target_process} завершен")
                self.process_pid = None
                time.sleep(2)
            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(2)
                
    def is_ea_server(self, ip):
        """Проверка, является ли IP сервером EA"""
        ea_prefixes = ['159.153.', '204.244.', '208.76.']
        return any(ip.startswith(prefix) for prefix in ea_prefixes)
        
    def setup_redirect(self):
        """Настройка перенаправления на основе перехваченных соединений"""
        if not self.caught_connections:
            print("\n❌ Нет перехваченных соединений для настройки")
            return
            
        print("\n" + "=" * 60)
        print("НАСТРОЙКА ПЕРЕНАПРАВЛЕНИЯ")
        print("=" * 60)
        
        # Группируем по портам
        ports = set()
        ips = set()
        
        for conn in self.caught_connections:
            ports.add(conn['remote_port'])
            ips.add(conn['remote_ip'])
            
        print(f"\nОбнаружены порты: {sorted(ports)}")
        print(f"Обнаружены IP: {sorted(ips)}")
        
        # Создаем правила для portproxy
        print("\n📝 Создание правил portproxy:")
        for port in sorted(ports):
            cmd = f'netsh interface portproxy add v4tov4 listenport={port} listenaddress=0.0.0.0 connectport={port} connectaddress=127.0.0.1'
            print(f"  {cmd}")
            
            try:
                subprocess.run(['netsh', 'interface', 'portproxy', 'add', 'v4tov4',
                              f'listenport={port}', 'listenaddress=0.0.0.0',
                              f'connectport={port}', 'connectaddress=127.0.0.1'],
                              capture_output=True)
                print(f"  ✅ Порт {port} перенаправлен")
            except Exception as e:
                print(f"  ❌ Ошибка: {e}")
                
        # Создаем правила для hosts
        print("\n📝 Записи для hosts файла:")
        domain_map = {
            9946: 'blaze.battlefield.com',
            18300: 'fesl.battlefield.com',
            17480: 'gosredirector.ea.com',
            42100: 'voice.battlefield.com'
        }
        
        for port in sorted(ports):
            domain = domain_map.get(port, f'unknown{port}.ea.com')
            entry = f"127.0.0.1 {domain}"
            print(f"  {entry}")
            
    def run(self):
        """Запуск мониторинга"""
        self.running = True
        
        if not self.find_process():
            print(f"⚠ Процесс {self.target_process} не найден")
            print("Ожидание запуска процесса...")
            
        try:
            self.monitor_connections()
        except KeyboardInterrupt:
            print("\n\n🛑 Мониторинг остановлен пользователем")
            
            if self.caught_connections:
                print(f"\n📊 Перехвачено {len(self.caught_connections)} соединений")
                answer = input("\nНастроить перенаправление? (y/n): ")
                if answer.lower() == 'y':
                    self.setup_redirect()
                    
    def stop(self):
        self.running = False

def main():
    print("=" * 60)
    print("SMART REDIRECTOR FOR BF4 SERVER")
    print("=" * 60)
    
    # Ищем процесс
    redirector = SmartRedirector()
    
    # Запускаем
    redirector.run()

if __name__ == "__main__":
    main()