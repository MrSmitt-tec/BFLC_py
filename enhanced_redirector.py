# enhanced_redirector.py
import psutil
import socket
import threading
import time
import subprocess
import re
from datetime import datetime

class EnhancedRedirector:
    """Улучшенный редиректор с мониторингом процессов"""
    
    def __init__(self, target_process="bf4_Server_Final.exe", gui=None):
        self.target_process = target_process
        self.gui = gui
        self.running = False
        self.process_pids = set()
        
        # Правила перенаправления
        self.redirect_rules = [
            {"original": "blaze.battlefield.com", "target": "127.0.0.1", "ports": [9946, 9947]},
            {"original": "fesl.battlefield.com", "target": "127.0.0.1", "ports": [18300, 18301]},
            {"original": "bf4master.ea.com", "target": "127.0.0.1", "ports": [9946]},
            {"original": "gosredirector.ea.com", "target": "127.0.0.1", "ports": [17480]},
        ]
        
    def start(self):
        """Запуск улучшенного редиректора"""
        self.running = True
        self.log("Запуск Enhanced Redirector...")
        
        # Настраиваем hosts файл (если есть права)
        self.setup_hosts()
        
        # Настраиваем перенаправление портов через netsh
        self.setup_port_forwarding()
        
        # Запускаем мониторинг процессов
        self.monitor_thread = threading.Thread(target=self.monitor_processes, daemon=True)
        self.monitor_thread.start()
        
        # Запускаем DNS сервер для подмены (опционально)
        self.start_dns_server()
        
        self.log("Enhanced Redirector запущен")
        
    def setup_hosts(self):
        """Настройка hosts файла"""
        try:
            hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
            
            # Читаем текущий hosts
            with open(hosts_path, 'r') as f:
                content = f.read()
                
            # Добавляем наши записи, если их нет
            new_entries = []
            for rule in self.redirect_rules:
                entry = f"127.0.0.1 {rule['original']}"
                if rule['original'] not in content:
                    new_entries.append(entry)
                    
            if new_entries:
                with open(hosts_path, 'a') as f:
                    f.write("\n# BF4 Redirector\n")
                    for entry in new_entries:
                        f.write(entry + "\n")
                self.log(f"Добавлено {len(new_entries)} записей в hosts")
            else:
                self.log("Записи в hosts уже существуют")
                
        except Exception as e:
            self.log(f"Не удалось изменить hosts: {e}")
            
    def setup_port_forwarding(self):
        """Настройка перенаправления портов через netsh"""
        try:
            # Очищаем старые правила
            subprocess.run("netsh interface portproxy reset", shell=True, capture_output=True)
            
            # Добавляем новые правила
            for rule in self.redirect_rules:
                for port in rule['ports']:
                    cmd = f'netsh interface portproxy add v4tov4 ' \
                          f'listenport={port} listenaddress=0.0.0.0 ' \
                          f'connectport={port} connectaddress={rule["target"]}'
                    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        self.log(f"Порт {port} -> {rule['target']}:{port}")
                    else:
                        self.log(f"Ошибка на порту {port}: {result.stderr}")
                        
        except Exception as e:
            self.log(f"Ошибка настройки portproxy: {e}")
            
    def monitor_processes(self):
        """Мониторинг целевых процессов"""
        self.log(f"Мониторинг процесса: {self.target_process}")
        
        while self.running:
            try:
                current_pids = set()
                
                # Ищем все экземпляры целевого процесса
                for proc in psutil.process_iter(['pid', 'name', 'connections']):
                    try:
                        if proc.info['name'] and proc.info['name'].lower() == self.target_process.lower():
                            pid = proc.info['pid']
                            current_pids.add(pid)
                            
                            # Если процесс новый, логируем его соединения
                            if pid not in self.process_pids:
                                self.log(f"Обнаружен процесс {self.target_process} (PID: {pid})")
                                self.log_process_connections(proc)
                                
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                        
                # Проверяем, какие процессы завершились
                for pid in self.process_pids - current_pids:
                    self.log(f"Процесс {self.target_process} (PID: {pid}) завершен")
                    
                self.process_pids = current_pids
                
                # Если есть активные процессы, проверяем их соединения
                if self.process_pids:
                    self.check_process_connections()
                    
                time.sleep(3)
                
            except Exception as e:
                self.log(f"Ошибка мониторинга: {e}")
                time.sleep(5)
                
    def log_process_connections(self, proc):
        """Логирование соединений процесса"""
        try:
            connections = proc.connections()
            
            if connections:
                self.log(f"  Соединения процесса {proc.info['pid']}:")
                for conn in connections:
                    if conn.raddr:
                        self.log(f"    {conn.laddr.ip}:{conn.laddr.port} -> "
                                f"{conn.raddr.ip}:{conn.raddr.port} [{conn.status}]")
        except:
            pass
            
    def check_process_connections(self):
        """Проверка соединений всех целевых процессов"""
        for pid in self.process_pids:
            try:
                proc = psutil.Process(pid)
                connections = proc.connections()
                
                for conn in connections:
                    if conn.raddr:
                        # Проверяем, не пытается ли процесс подключиться к реальным серверам EA
                        self.check_and_redirect(conn)
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
    def check_and_redirect(self, connection):
        """Проверка и перенаправление соединения"""
        if not connection.raddr:
            return
            
        remote_ip = connection.raddr.ip
        remote_port = connection.raddr.port
        
        # Список известных IP EA (можно дополнить)
        ea_ips = [
            "159.153.64.", "159.153.92.", "159.153.124.",
            "159.153.144.", "159.153.208.", "159.153.240."
        ]
        
        for ea_ip in ea_ips:
            if remote_ip.startswith(ea_ip):
                self.log(f"⚠ ОБНАРУЖЕНО ПОДКЛЮЧЕНИЕ К EA: {remote_ip}:{remote_port}")
                self.log(f"  Процесс пытается подключиться напрямую к серверам EA!")
                self.log(f"  Убедитесь, что hosts файл настроен правильно")
                break
                
    def start_dns_server(self):
        """Запуск простого DNS сервера (опционально)"""
        try:
            # Здесь можно добавить DNS сервер из предыдущего примера
            self.log("DNS сервер не запущен (опционально)")
        except:
            pass
            
    def capture_process_traffic(self, pid):
        """Захват трафика конкретного процесса"""
        # Для захвата трафика конкретного процесса
        # можно использовать Windows Filtering Platform (WFP)
        # или библиотеку like WinDivert с фильтрацией по PID
        self.log(f"Функция захвата трафика для PID {pid} в разработке")
        
    def stop(self):
        """Остановка редиректора"""
        self.running = False
        
        # Очищаем portproxy
        try:
            subprocess.run("netsh interface portproxy reset", shell=True)
            self.log("Правила portproxy очищены")
        except:
            pass
            
        self.log("Enhanced Redirector остановлен")
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] [ENHANCED] {message}"
        print(log_msg)
        
        if self.gui:
            self.gui.log(log_msg)