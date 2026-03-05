# redirector.py
import socket
import select
import threading
import struct
import time
import json
import os
import signal
import sys
from datetime import datetime
from collections import defaultdict

class TrafficRedirector:
    """Перенаправляет трафик с игровых портов на мастер-сервер"""
    
    # Маппинг портов (оригинальный -> локальный)
    REDIRECT_RULES = [
        # Blaze (аутентификация, список серверов)
        {"src_port": 9946, "dst_host": "127.0.0.1", "dst_port": 9946, "protocol": "TCP", "name": "Blaze"},
        {"src_port": 9947, "dst_host": "127.0.0.1", "dst_port": 9946, "protocol": "TCP", "name": "Blaze Alt"},
        
        # FESL (игровые серверы)
        {"src_port": 18300, "dst_host": "127.0.0.1", "dst_port": 18300, "protocol": "TCP", "name": "FESL"},
        {"src_port": 18301, "dst_host": "127.0.0.1", "dst_port": 18300, "protocol": "TCP", "name": "FESL Alt"},
        
        # Игровые порты (клиент-сервер)
        {"src_port": 25200, "dst_host": "127.0.0.1", "dst_port": 25200, "protocol": "UDP", "name": "Game Port"},
        {"src_port": 36500, "dst_host": "127.0.0.1", "dst_port": 36500, "protocol": "UDP", "name": "Voice"},
        
        # Дополнительные порты EA
        {"src_port": 9988, "dst_host": "127.0.0.1", "dst_port": 9988, "protocol": "TCP", "name": "EA Download"},
        {"src_port": 42100, "dst_host": "127.0.0.1", "dst_port": 42100, "protocol": "UDP", "name": "EA Voice"},
    ]
    
    # Домены для подмены DNS
    DNS_REDIRECTS = {
        "blaze.battlefield.com": "127.0.0.1",
        "fesl.battlefield.com": "127.0.0.1",
        "bf4master.ea.com": "127.0.0.1",
        "bf4.fesl.ea.com": "127.0.0.1",
        "battlefield.com": "127.0.0.1",
        "ea.com": "127.0.0.1",
        "dns.ea.com": "127.0.0.1",
        "gosredirector.ea.com": "127.0.0.1",
        "gosgvaprod-1.ea.com": "127.0.0.1",
        "blaze-dlc.ea.com": "127.0.0.1",
    }
    
    def __init__(self, gui=None):
        self.gui = gui
        self.running = False
        self.tcp_proxies = []
        self.udp_proxies = []
        self.stats = {
            'tcp_connections': 0,
            'udp_packets': 0,
            'bytes_transferred': 0,
            'start_time': None
        }
        
    def start(self):
        """Запуск всех прокси"""
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        self.log("=" * 60)
        self.log("ЗАПУСК TRAFFIC REDIRECTOR")
        self.log("=" * 60)
        
        # Проверяем доступность мастер-сервера
        self.check_master_server()
        
        # Запускаем TCP прокси для каждого правила
        for rule in self.REDIRECT_RULES:
            if rule["protocol"] == "TCP":
                proxy = TCPProxy(rule, self)
                self.tcp_proxies.append(proxy)
                proxy.start()
            elif rule["protocol"] == "UDP":
                proxy = UDPProxy(rule, self)
                self.udp_proxies.append(proxy)
                proxy.start()
                
        # Запускаем DNS сервер для подмены запросов
        self.dns_server = DNSRedirector(self.DNS_REDIRECTS, self)
        self.dns_server.start()
        
        # Запускаем мониторинг
        self.monitor_thread = threading.Thread(target=self.monitor_traffic, daemon=True)
        self.monitor_thread.start()
        
        self.log("✓ Все прокси запущены")
        self.log("=" * 60)
        
    def stop(self):
        """Остановка всех прокси"""
        self.log("Остановка редиректора...")
        self.running = False
        
        for proxy in self.tcp_proxies:
            proxy.stop()
        for proxy in self.udp_proxies:
            proxy.stop()
            
        if hasattr(self, 'dns_server'):
            self.dns_server.stop()
            
        self.log("Редиректор остановлен")
        
    def check_master_server(self):
        """Проверка доступности мастер-сервера"""
        import socket
        
        for rule in self.REDIRECT_RULES[:2]:  # Проверяем первые два правила (Blaze)
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                result = sock.connect_ex((rule["dst_host"], rule["dst_port"]))
                sock.close()
                
                if result == 0:
                    self.log(f"✓ Мастер-сервер доступен на {rule['dst_host']}:{rule['dst_port']}")
                else:
                    self.log(f"⚠ Мастер-сервер НЕ доступен на {rule['dst_host']}:{rule['dst_port']}")
                    self.log("  Убедитесь, что мастер-сервер запущен!")
            except:
                pass
                
    def monitor_traffic(self):
        """Мониторинг трафика"""
        while self.running:
            time.sleep(5)
            if self.stats['bytes_transferred'] > 0:
                elapsed = (datetime.now() - self.stats['start_time']).seconds
                rate = self.stats['bytes_transferred'] / elapsed if elapsed > 0 else 0
                self.log(f"Статистика: TCP: {self.stats['tcp_connections']}, "
                        f"UDP: {self.stats['udp_packets']}, "
                        f"Трафик: {self.stats['bytes_transferred']/1024:.1f} KB, "
                        f"Скорость: {rate/1024:.1f} KB/s")
                        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] [REDIRECTOR] {message}"
        print(log_msg)
        
        if self.gui:
            self.gui.log(log_msg)

class TCPProxy(threading.Thread):
    """TCP прокси для перенаправления трафика"""
    
    def __init__(self, rule, redirector):
        threading.Thread.__init__(self, daemon=True)
        self.rule = rule
        self.redirector = redirector
        self.running = False
        self.server_socket = None
        self.connections = []
        
    def run(self):
        """Запуск TCP прокси"""
        self.running = True
        self.redirector.log(f"Запуск TCP прокси: порт {self.rule['src_port']} -> "
                           f"{self.rule['dst_host']}:{self.rule['dst_port']} [{self.rule['name']}]")
        
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('0.0.0.0', self.rule['src_port']))
            self.server_socket.listen(50)
            self.server_socket.setblocking(False)
            
            while self.running:
                try:
                    client_sock, addr = self.server_socket.accept()
                    self.redirector.log(f"TCP соединение: {addr[0]}:{addr[1]} -> "
                                       f"порт {self.rule['src_port']} ({self.rule['name']})")
                    
                    # Создаем соединение с целевым сервером
                    target_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    target_sock.connect((self.rule['dst_host'], self.rule['dst_port']))
                    
                    # Запускаем обработку соединения
                    handler = TCPConnectionHandler(client_sock, target_sock, self.rule, self.redirector)
                    handler.start()
                    self.connections.append(handler)
                    
                except socket.error:
                    time.sleep(0.01)
                    
        except Exception as e:
            self.redirector.log(f"Ошибка TCP прокси на порту {self.rule['src_port']}: {e}")
            
    def stop(self):
        """Остановка прокси"""
        self.running = False
        for conn in self.connections:
            conn.stop()
        if self.server_socket:
            self.server_socket.close()

class TCPConnectionHandler(threading.Thread):
    """Обработчик одного TCP соединения"""
    
    def __init__(self, client_sock, target_sock, rule, redirector):
        threading.Thread.__init__(self, daemon=True)
        self.client_sock = client_sock
        self.target_sock = target_sock
        self.rule = rule
        self.redirector = redirector
        self.running = True
        
    def run(self):
        """Обработка двунаправленного потока данных"""
        self.redirector.stats['tcp_connections'] += 1
        
        sockets = [self.client_sock, self.target_sock]
        
        while self.running:
            try:
                readable, _, _ = select.select(sockets, [], [], 1.0)
                
                for sock in readable:
                    data = sock.recv(4096)
                    if not data:
                        self.running = False
                        break
                        
                    # Перенаправляем данные
                    if sock is self.client_sock:
                        self.target_sock.send(data)
                        self.redirector.stats['bytes_transferred'] += len(data)
                        self.log_traffic("→", data[:50])
                    else:
                        self.client_sock.send(data)
                        self.redirector.stats['bytes_transferred'] += len(data)
                        self.log_traffic("←", data[:50])
                        
            except Exception as e:
                self.running = False
                break
                
        self.cleanup()
        
    def log_traffic(self, direction, data):
        """Логирование трафика (только для отладки)"""
        if len(data) > 0 and self.redirector.stats['bytes_transferred'] < 10000:  # Первые 10KB
            hex_data = ' '.join(f'{b:02x}' for b in data[:16])
            self.redirector.log(f"{direction} [{self.rule['name']}] {hex_data}...")
            
    def cleanup(self):
        """Очистка соединений"""
        try:
            self.client_sock.close()
        except:
            pass
        try:
            self.target_sock.close()
        except:
            pass
            
    def stop(self):
        self.running = False

class UDPProxy(threading.Thread):
    """UDP прокси для перенаправления трафика"""
    
    def __init__(self, rule, redirector):
        threading.Thread.__init__(self, daemon=True)
        self.rule = rule
        self.redirector = redirector
        self.running = False
        self.socket = None
        self.client_addresses = {}  # mapping for bidirectional
        
    def run(self):
        """Запуск UDP прокси"""
        self.running = True
        self.redirector.log(f"Запуск UDP прокси: порт {self.rule['src_port']} -> "
                           f"{self.rule['dst_host']}:{self.rule['dst_port']} [{self.rule['name']}]")
        
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('0.0.0.0', self.rule['src_port']))
            self.socket.settimeout(0.1)
            
            # Создаем сокет для отправки на целевой сервер
            self.target_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            
            while self.running:
                try:
                    data, addr = self.socket.recvfrom(4096)
                    self.redirector.stats['udp_packets'] += 1
                    self.redirector.stats['bytes_transferred'] += len(data)
                    
                    # Сохраняем соответствие адреса для ответов
                    key = (self.rule['dst_host'], self.rule['dst_port'])
                    self.client_addresses[key] = addr
                    
                    # Отправляем на целевой сервер
                    self.target_socket.sendto(data, (self.rule['dst_host'], self.rule['dst_port']))
                    
                    # Логируем (только первые пакеты)
                    if self.redirector.stats['udp_packets'] < 10:
                        hex_data = ' '.join(f'{b:02x}' for b in data[:16])
                        self.redirector.log(f"UDP → [{self.rule['name']}] {hex_data}...")
                        
                    # Проверяем ответы
                    self.check_responses()
                    
                except socket.timeout:
                    self.check_responses()
                    
        except Exception as e:
            self.redirector.log(f"Ошибка UDP прокси на порту {self.rule['src_port']}: {e}")
            
    def check_responses(self):
        """Проверка ответов от целевого сервера"""
        try:
            self.target_socket.settimeout(0.01)
            data, addr = self.target_socket.recvfrom(4096)
            
            # Находим клиента для этого ответа
            client_addr = self.client_addresses.get(addr)
            if client_addr:
                self.socket.sendto(data, client_addr)
                
                if self.redirector.stats['udp_packets'] < 10:
                    hex_data = ' '.join(f'{b:02x}' for b in data[:16])
                    self.redirector.log(f"UDP ← [{self.rule['name']}] {hex_data}...")
                    
        except socket.timeout:
            pass
        except Exception as e:
            pass
            
    def stop(self):
        self.running = False
        if self.socket:
            self.socket.close()
        if hasattr(self, 'target_socket'):
            self.target_socket.close()

class DNSRedirector(threading.Thread):
    """Простой DNS сервер для подмены доменных имен"""
    
    def __init__(self, redirects, redirector):
        threading.Thread.__init__(self, daemon=True)
        self.redirects = redirects
        self.redirector = redirector
        self.running = False
        self.socket = None
        
    def run(self):
        """Запуск DNS сервера на порту 53"""
        self.running = True
        self.redirector.log("Запуск DNS сервера на порту 53...")
        
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('0.0.0.0', 53))
            self.socket.settimeout(0.5)
            
            while self.running:
                try:
                    data, addr = self.socket.recvfrom(512)
                    response = self.handle_dns_query(data)
                    if response:
                        self.socket.sendto(response, addr)
                except socket.timeout:
                    continue
                except Exception as e:
                    self.redirector.log(f"Ошибка DNS: {e}")
                    
        except PermissionError:
            self.redirector.log("⚠ Не удалось запустить DNS сервер на порту 53 (требуются права администратора)")
            self.redirector.log("  Используйте hosts файл или запустите от имени администратора")
        except Exception as e:
            self.redirector.log(f"Ошибка запуска DNS сервера: {e}")
            
    def handle_dns_query(self, data):
        """Обработка DNS запроса"""
        try:
            # Простой парсинг DNS запроса
            transaction_id = data[:2]
            flags = data[2:4]
            questions = struct.unpack('>H', data[4:6])[0]
            
            # Извлекаем доменное имя
            offset = 12
            domain_parts = []
            
            while offset < len(data):
                length = data[offset]
                if length == 0:
                    offset += 1
                    break
                offset += 1
                domain_parts.append(data[offset:offset+length].decode('ascii', errors='ignore'))
                offset += length
                
            domain = '.'.join(domain_parts).lower()
            
            # Проверяем, нужно ли перенаправлять
            if domain in self.redirects:
                ip = self.redirects[domain]
                self.redirector.log(f"DNS запрос: {domain} -> {ip}")
                
                # Формируем ответ
                response = bytearray()
                response.extend(transaction_id)
                response.extend(b'\x81\x80')  # Стандартные флаги ответа
                response.extend(struct.pack('>H', questions))  # Вопросов
                response.extend(struct.pack('>H', 1))  # Ответов
                response.extend(struct.pack('>H', 0))  # Authority RRs
                response.extend(struct.pack('>H', 0))  # Additional RRs
                
                # Копируем вопрос из запроса
                response.extend(data[12:offset])
                
                # Добавляем ответ (A запись)
                response.extend(b'\xc0\x0c')  # Pointer к домену
                response.extend(b'\x00\x01')  # Type A
                response.extend(b'\x00\x01')  # Class IN
                response.extend(struct.pack('>I', 300))  # TTL 5 минут
                response.extend(struct.pack('>H', 4))  # Длина данных
                
                # IP адрес
                ip_parts = [int(x) for x in ip.split('.')]
                response.extend(bytes(ip_parts))
                
                return bytes(response)
                
        except Exception as e:
            pass
            
        return None
        
    def stop(self):
        self.running = False
        if self.socket:
            self.socket.close()

class RedirectorGUI:
    """GUI для редиректора"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Traffic Redirector v1.0")
        self.root.geometry("800x500")
        
        self.redirector = None
        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель
        control_frame = ttk.LabelFrame(self.root, text="Управление", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        self.start_btn = ttk.Button(control_frame, text="Запустить редиректор", 
                                    command=self.start_redirector)
        self.start_btn.pack(side="left", padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="Остановить", 
                                   command=self.stop_redirector, state="disabled")
        self.stop_btn.pack(side="left", padx=5)
        
        self.status_label = ttk.Label(control_frame, text="Статус: Остановлен", foreground="red")
        self.status_label.pack(side="left", padx=20)
        
        # Статистика
        stats_frame = ttk.LabelFrame(self.root, text="Статистика", padding=10)
        stats_frame.pack(fill="x", padx=10, pady=5)
        
        self.stats_text = tk.Text(stats_frame, height=5, width=60)
        self.stats_text.pack()
        
        # Таблица портов
        ports_frame = ttk.LabelFrame(self.root, text="Активные прокси", padding=10)
        ports_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("port", "target", "protocol", "name", "status")
        self.ports_tree = ttk.Treeview(ports_frame, columns=columns, show="headings", height=8)
        
        self.ports_tree.heading("port", text="Порт")
        self.ports_tree.heading("target", text="Цель")
        self.ports_tree.heading("protocol", text="Протокол")
        self.ports_tree.heading("name", text="Описание")
        self.ports_tree.heading("status", text="Статус")
        
        self.ports_tree.column("port", width=80)
        self.ports_tree.column("target", width=150)
        self.ports_tree.column("protocol", width=70)
        self.ports_tree.column("name", width=200)
        self.ports_tree.column("status", width=100)
        
        scrollbar = ttk.Scrollbar(ports_frame, orient="vertical", command=self.ports_tree.yview)
        self.ports_tree.configure(yscrollcommand=scrollbar.set)
        
        self.ports_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Заполняем таблицу
        for rule in TrafficRedirector.REDIRECT_RULES:
            self.ports_tree.insert("", "end", values=(
                rule["src_port"],
                f"{rule['dst_host']}:{rule['dst_port']}",
                rule["protocol"],
                rule["name"],
                "Ожидает"
            ))
            
        # Лог
        log_frame = ttk.LabelFrame(self.root, text="Лог событий", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10)
        self.log_text.pack(fill="both", expand=True)
        
    def start_redirector(self):
        """Запуск редиректора"""
        try:
            self.redirector = TrafficRedirector(gui=self)
            
            # Запускаем в отдельном потоке
            thread = threading.Thread(target=self.redirector.start, daemon=True)
            thread.start()
            
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.status_label.config(text="Статус: Запущен", foreground="green")
            
            # Обновляем статус в таблице
            for item in self.ports_tree.get_children():
                self.ports_tree.set(item, "status", "Активен")
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить редиректор: {e}")
            
    def stop_redirector(self):
        """Остановка редиректора"""
        if self.redirector:
            self.redirector.stop()
            
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_label.config(text="Статус: Остановлен", foreground="red")
        
        for item in self.ports_tree.get_children():
            self.ports_tree.set(item, "status", "Остановлен")
            
        self.log("Редиректор остановлен")
        
    def log(self, message):
        """Добавление сообщения в лог"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        
        # Обновляем статистику если есть
        if self.redirector and hasattr(self.redirector, 'stats'):
            stats = self.redirector.stats
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(tk.END, 
                f"TCP соединений: {stats['tcp_connections']}\n"
                f"UDP пакетов: {stats['udp_packets']}\n"
                f"Передано данных: {stats['bytes_transferred']/1024:.1f} KB\n"
                f"Время работы: {self.get_uptime(stats['start_time'])}\n"
            )
            
    def get_uptime(self, start_time):
        """Получение времени работы"""
        if not start_time:
            return "0:00"
        elapsed = (datetime.now() - start_time).seconds
        hours = elapsed // 3600
        minutes = (elapsed % 3600) // 60
        return f"{hours}:{minutes:02d}"
        
    def run(self):
        self.root.mainloop()

# Отдельный скрипт для запуска редиректора
if __name__ == "__main__":
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
    
    app = RedirectorGUI()
    app.run()