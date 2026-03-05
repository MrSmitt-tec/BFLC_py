# simplified_debugger.py
import psutil
import socket
import threading
import time
import os
import sys
import subprocess
import re
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import json

class SimplifiedBF4Debugger:
    """Упрощенный отладчик без зависимостей от pywin32"""
    
    def __init__(self, gui=None):
        self.gui = gui
        self.process_name = "bf4_Server_Final.exe"
        self.process = None
        self.process_pid = None
        self.running = False
        self.monitoring = False
        
        # Хранилище информации
        self.process_info = {}
        self.connections = []
        
    def find_process(self):
        """Поиск процесса по имени"""
        found_processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline', 'username', 'create_time']):
            try:
                proc_name = proc.info['name'] or ""
                if self.process_name.lower() in proc_name.lower():
                    found_processes.append(proc)
                    self.log(f"Найден процесс: {proc.info['name']} (PID: {proc.info['pid']})")
            except:
                continue
                
        if not found_processes:
            self.log(f"❌ Процесс {self.process_name} не найден!")
            self.search_similar_processes()
            return None
            
        return found_processes[0]
        
    def search_similar_processes(self):
        """Поиск похожих процессов"""
        self.log("\n🔍 Поиск похожих процессов:")
        
        keywords = ['bf4', 'battlefield', 'server', 'bf', 'f4']
        
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                name = proc.info['name'].lower()
                for keyword in keywords:
                    if keyword in name:
                        self.log(f"  - {proc.info['name']} (PID: {proc.info['pid']})")
                        break
            except:
                pass
                
    def get_process_info(self, proc):
        """Получение информации о процессе"""
        try:
            pid = proc.info['pid']
            self.log(f"\n=== Информация о процессе PID:{pid} ===")
            
            # Основная информация
            self.process_info = {
                'pid': pid,
                'name': proc.info['name'],
                'exe': proc.info['exe'],
                'cmdline': proc.info['cmdline'],
                'username': proc.info['username'],
                'create_time': datetime.fromtimestamp(proc.info['create_time']).strftime('%Y-%m-%d %H:%M:%S')
            }
            
            self.log(f"Имя: {self.process_info['name']}")
            self.log(f"PID: {self.process_info['pid']}")
            self.log(f"Путь: {self.process_info['exe']}")
            self.log(f"Пользователь: {self.process_info['username']}")
            self.log(f"Запущен: {self.process_info['create_time']}")
            
            if proc.info['cmdline']:
                self.log(f"Команда: {' '.join(proc.info['cmdline'])}")
                
            # Получаем информацию о памяти и CPU
            try:
                cpu_percent = proc.cpu_percent()
                memory_info = proc.memory_info()
                memory_percent = proc.memory_percent()
                
                self.log(f"\nРесурсы:")
                self.log(f"  CPU: {cpu_percent:.1f}%")
                self.log(f"  RAM: {memory_info.rss / 1024 / 1024:.1f} MB")
                self.log(f"  RAM %: {memory_percent:.1f}%")
            except:
                pass
                
            # Получаем сетевые соединения
            self.get_connections(proc)
            
            return True
            
        except Exception as e:
            self.log(f"Ошибка при получении информации: {e}")
            return False
            
    def get_connections(self, proc):
        """Получение сетевых соединений"""
        try:
            connections = proc.connections()
            self.connections = []
            
            if connections:
                self.log(f"\nСетевые соединения ({len(connections)}):")
                
                for conn in connections:
                    conn_info = {
                        'fd': conn.fd,
                        'family': 'IPv4' if conn.family == socket.AF_INET else 'IPv6',
                        'type': 'TCP' if conn.type == socket.SOCK_STREAM else 'UDP',
                        'laddr': f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "N/A",
                        'raddr': f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "N/A",
                        'status': conn.status
                    }
                    self.connections.append(conn_info)
                    
                    if conn.raddr:
                        self.log(f"  {conn_info['laddr']} -> {conn_info['raddr']} [{conn.status}]")
                        
                        # Проверяем на подключения к EA
                        if self.is_ea_server(conn.raddr.ip):
                            self.log(f"  ⚠ ПОДКЛЮЧЕНИЕ К EA: {conn.raddr.ip}:{conn.raddr.port}")
                    elif conn.status == 'LISTEN':
                        self.log(f"  СЛУШАЕТ: {conn_info['laddr']}")
            else:
                self.log("\nНет активных сетевых соединений")
                
        except Exception as e:
            self.log(f"Ошибка при получении соединений: {e}")
            
    def is_ea_server(self, ip):
        """Проверка, является ли IP адресом EA"""
        ea_ranges = [
            '159.153.', '159.153.64.', '159.153.92.', '159.153.124.',
            '159.153.144.', '159.153.208.', '159.153.240.'
        ]
        return any(ip.startswith(range) for range in ea_ranges)
        
    def monitor_activity(self):
        """Мониторинг активности процесса"""
        self.log("\n=== МОНИТОРИНГ АКТИВНОСТИ ===")
        
        last_connections = []
        
        while self.monitoring and self.process:
            try:
                proc = psutil.Process(self.process_pid)
                
                # Получаем текущие соединения
                current = proc.connections()
                
                # Ищем новые соединения
                for conn in current:
                    if conn.raddr:
                        conn_str = f"{conn.laddr.ip}:{conn.laddr.port}->{conn.raddr.ip}:{conn.raddr.port}"
                        if conn_str not in last_connections:
                            self.log(f"[{datetime.now().strftime('%H:%M:%S')}] "
                                    f"НОВОЕ: {conn.laddr.ip}:{conn.laddr.port} -> "
                                    f"{conn.raddr.ip}:{conn.raddr.port} [{conn.status}]")
                            
                            # Сохраняем для сравнения
                            last_connections.append(conn_str)
                            if len(last_connections) > 100:
                                last_connections = last_connections[-100:]
                                
                time.sleep(2)
                
            except psutil.NoSuchProcess:
                self.log("❌ Процесс завершен")
                break
            except Exception as e:
                self.log(f"Ошибка мониторинга: {e}")
                time.sleep(5)
                
    def check_port_availability(self):
        """Проверка доступности портов"""
        self.log("\n=== ПРОВЕРКА ПОРТОВ ===")
        
        ports_to_check = [9946, 18300, 25200, 36500, 9988, 42100]
        
        for port in ports_to_check:
            try:
                # Проверяем TCP порты
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('127.0.0.1', port))
                sock.close()
                
                if result == 0:
                    self.log(f"  Порт {port}: ЗАНЯТ (уже используется)")
                else:
                    self.log(f"  Порт {port}: СВОБОДЕН")
                    
            except:
                self.log(f"  Порт {port}: ОШИБКА ПРОВЕРКИ")
                
    def run_netstat(self):
        """Запуск netstat для получения информации"""
        self.log("\n=== NETSTAT ДЛЯ ПРОЦЕССА ===")
        
        if not self.process_pid:
            self.log("Нет PID процесса")
            return
            
        try:
            # Запускаем netstat
            result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            found = False
            for line in lines:
                if str(self.process_pid) in line and ('ESTABLISHED' in line or 'LISTENING' in line):
                    self.log(f"  {line.strip()}")
                    found = True
                    
            if not found:
                self.log("  Нет записей в netstat для этого процесса")
                
        except Exception as e:
            self.log(f"Ошибка запуска netstat: {e}")
            
    def check_firewall_rules(self):
        """Проверка правил брандмауэра"""
        self.log("\n=== ПРОВЕРКА БРАНДМАУЭРА ===")
        
        try:
            # Проверяем правила для нашего процесса
            result = subprocess.run(
                ['netsh', 'advfirewall', 'firewall', 'show', 'rule', 'name=all'],
                capture_output=True, text=True
            )
            
            lines = result.stdout.split('\n')
            bf4_rules = []
            
            for line in lines:
                if 'bf4' in line.lower() or 'battlefield' in line.lower() or 'server' in line.lower():
                    bf4_rules.append(line.strip())
                    
            if bf4_rules:
                self.log("Найдены правила брандмауэра для BF4:")
                for rule in bf4_rules[:10]:
                    self.log(f"  {rule}")
            else:
                self.log("Нет специальных правил для BF4")
                
        except Exception as e:
            self.log(f"Ошибка проверки брандмауэра: {e}")
            
    def create_redirect_rules(self):
        """Создание правил перенаправления через netsh"""
        self.log("\n=== СОЗДАНИЕ ПРАВИЛ ПЕРЕНАПРАВЛЕНИЯ ===")
        
        rules = [
            {'port': 18300, 'target': '127.0.0.1'},  # FESL
            {'port': 9946, 'target': '127.0.0.1'},   # Blaze
            {'port': 25200, 'target': '127.0.0.1'},  # Game
        ]
        
        try:
            # Очищаем старые правила
            subprocess.run(['netsh', 'interface', 'portproxy', 'reset'], 
                         capture_output=True)
            self.log("Очищены старые правила portproxy")
            
            # Создаем новые правила
            for rule in rules:
                cmd = [
                    'netsh', 'interface', 'portproxy', 'add', 'v4tov4',
                    f'listenport={rule["port"]}',
                    'listenaddress=0.0.0.0',
                    f'connectport={rule["port"]}',
                    f'connectaddress={rule["target"]}'
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.log(f"  Порт {rule['port']} -> {rule['target']}:{rule['port']} [OK]")
                else:
                    self.log(f"  Порт {rule['port']}: ОШИБКА - {result.stderr}")
                    
            # Показываем созданные правила
            result = subprocess.run(['netsh', 'interface', 'portproxy', 'show', 'all'],
                                  capture_output=True, text=True)
            self.log("\nТекущие правила portproxy:")
            for line in result.stdout.split('\n'):
                if ':' in line:
                    self.log(f"  {line.strip()}")
                    
        except Exception as e:
            self.log(f"Ошибка создания правил: {e}")
            
    def test_connection(self, host='127.0.0.1', port=18300):
        """Тестирование подключения к порту"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((host, port))
            sock.close()
            
            if result == 0:
                self.log(f"  ✓ Успешное подключение к {host}:{port}")
                return True
            else:
                self.log(f"  ✗ Не удалось подключиться к {host}:{port} (код: {result})")
                return False
        except Exception as e:
            self.log(f"  ✗ Ошибка подключения к {host}:{port}: {e}")
            return False
            
    def start(self):
        """Запуск отладчика"""
        self.running = True
        self.log("=" * 60)
        self.log("ЗАПУСК УПРОЩЕННОГО ОТЛАДЧИКА BF4")
        self.log("=" * 60)
        
        # Ищем процесс
        proc = self.find_process()
        
        if proc:
            self.process = proc
            self.process_pid = proc.info['pid']
            
            # Получаем информацию
            self.get_process_info(proc)
            
            # Проверяем порты
            self.check_port_availability()
            
            # Проверяем брандмауэр
            self.check_firewall_rules()
            
            # Запускаем netstat
            self.run_netstat()
            
            # Спрашиваем о создании правил
            if self.gui:
                self.gui.ask_create_rules()
                
        else:
            self.log("\n💡 Советы:")
            self.log("  1. Убедитесь, что сервер запущен")
            self.log("  2. Проверьте диспетчер задач")
            self.log("  3. Запустите сервер от имени администратора")
            
    def stop(self):
        """Остановка отладчика"""
        self.monitoring = False
        self.running = False
        self.log("\nОтладка остановлена")
        
    def log(self, message):
        """Логирование"""
        print(message)
        if self.gui:
            self.gui.log(message)

class SimplifiedGUI:
    """Упрощенный GUI для отладчика"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Server Debugger (Simplified)")
        self.root.geometry("900x600")
        
        self.debugger = None
        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель
        control_frame = ttk.LabelFrame(self.root, text="Управление", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(control_frame, text="Процесс:").grid(row=0, column=0, padx=5)
        self.process_name_var = tk.StringVar(value="bf4_Server_Final.exe")
        process_entry = ttk.Entry(control_frame, textvariable=self.process_name_var, width=30)
        process_entry.grid(row=0, column=1, padx=5)
        
        self.start_btn = ttk.Button(control_frame, text="Начать отладку", 
                                    command=self.start_debugging)
        self.start_btn.grid(row=0, column=2, padx=5)
        
        self.monitor_btn = ttk.Button(control_frame, text="Мониторинг", 
                                      command=self.start_monitoring, state="disabled")
        self.monitor_btn.grid(row=0, column=3, padx=5)
        
        self.rules_btn = ttk.Button(control_frame, text="Создать правила", 
                                    command=self.create_rules, state="disabled")
        self.rules_btn.grid(row=0, column=4, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="Остановить", 
                                   command=self.stop_debugging, state="disabled")
        self.stop_btn.grid(row=0, column=5, padx=5)
        
        # Информация о процессе
        info_frame = ttk.LabelFrame(self.root, text="Информация о процессе", padding=10)
        info_frame.pack(fill="x", padx=10, pady=5)
        
        self.info_text = scrolledtext.ScrolledText(info_frame, height=8)
        self.info_text.pack(fill="x")
        
        # Соединения
        conn_frame = ttk.LabelFrame(self.root, text="Сетевые соединения", padding=10)
        conn_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("local", "remote", "status", "type")
        self.conn_tree = ttk.Treeview(conn_frame, columns=columns, show="headings", height=8)
        
        self.conn_tree.heading("local", text="Локальный адрес")
        self.conn_tree.heading("remote", text="Удаленный адрес")
        self.conn_tree.heading("status", text="Статус")
        self.conn_tree.heading("type", text="Тип")
        
        self.conn_tree.column("local", width=200)
        self.conn_tree.column("remote", width=200)
        self.conn_tree.column("status", width=100)
        self.conn_tree.column("type", width=80)
        
        scrollbar = ttk.Scrollbar(conn_frame, orient="vertical", command=self.conn_tree.yview)
        self.conn_tree.configure(yscrollcommand=scrollbar.set)
        
        self.conn_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Лог
        log_frame = ttk.LabelFrame(self.root, text="Лог событий", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10)
        self.log_text.pack(fill="both", expand=True)
        
        # Статус
        self.status_label = ttk.Label(self.root, text="Готов к работе", relief="sunken")
        self.status_label.pack(fill="x", padx=10, pady=5)
        
        # Запускаем обновление
        self.update_display()
        
    def start_debugging(self):
        """Запуск отладки"""
        try:
            self.debugger = SimplifiedBF4Debugger(gui=self)
            self.debugger.process_name = self.process_name_var.get()
            
            thread = threading.Thread(target=self.debugger.start, daemon=True)
            thread.start()
            
            self.start_btn.config(state="disabled")
            self.monitor_btn.config(state="normal")
            self.rules_btn.config(state="normal")
            self.stop_btn.config(state="normal")
            self.status_label.config(text="Статус: Отладка запущена")
            
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            
    def start_monitoring(self):
        """Запуск мониторинга"""
        if self.debugger:
            self.debugger.monitoring = True
            thread = threading.Thread(target=self.debugger.monitor_activity, daemon=True)
            thread.start()
            self.monitor_btn.config(state="disabled")
            self.log("Мониторинг запущен")
            
    def create_rules(self):
        """Создание правил перенаправления"""
        if self.debugger:
            self.debugger.create_redirect_rules()
            
    def stop_debugging(self):
        """Остановка отладки"""
        if self.debugger:
            self.debugger.stop()
            
        self.start_btn.config(state="normal")
        self.monitor_btn.config(state="disabled")
        self.rules_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        self.status_label.config(text="Статус: Остановлен")
        
    def update_display(self):
        """Обновление отображения"""
        if self.debugger and self.debugger.process_info:
            # Обновляем информацию
            self.info_text.delete(1.0, tk.END)
            for key, value in self.debugger.process_info.items():
                self.info_text.insert(tk.END, f"{key}: {value}\n")
                
        if self.debugger and self.debugger.connections:
            # Обновляем список соединений
            for item in self.conn_tree.get_children():
                self.conn_tree.delete(item)
                
            for conn in self.debugger.connections:
                self.conn_tree.insert("", "end", values=(
                    conn['laddr'],
                    conn['raddr'],
                    conn['status'],
                    conn['type']
                ))
                
        self.root.after(2000, self.update_display)
        
    def log(self, message):
        """Добавление сообщения в лог"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        
    def ask_create_rules(self):
        """Запрос на создание правил"""
        result = messagebox.askyesno(
            "Правила перенаправления",
            "Создать правила перенаправления портов?\n"
            "(требуются права администратора)"
        )
        if result:
            self.create_rules()
            
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    # Проверяем наличие psutil
    try:
        import psutil
    except ImportError:
        print("Ошибка: не установлен psutil")
        print("Установите: pip install psutil")
        sys.exit(1)
        
    app = SimplifiedGUI()
    app.run()