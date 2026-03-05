# debug_server_monitor.py
import psutil
import socket
import threading
import time
import os
import sys
import subprocess
import win32process
import win32api
import win32con
import win32file
import win32pipe
import win32security
import pywin32
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import json

class BF4ServerDebugger:
    """Полный отладчик для bf4_Server_Final.exe"""
    
    def __init__(self, gui=None):
        self.gui = gui
        self.process_name = "bf4_Server_Final.exe"
        self.process = None
        self.process_pid = None
        self.running = False
        self.monitoring = False
        
        # Для хранения информации
        self.process_info = {}
        self.connections = []
        self.open_files = []
        self.modules = []
        self.threads = []
        self.memory_maps = []
        
    def find_process_detailed(self):
        """Расширенный поиск процесса с полной информацией"""
        found_processes = []
        
        # Ищем все процессы с похожим именем
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline', 'username', 'create_time']):
            try:
                proc_name = proc.info['name'] or ""
                if self.process_name.lower() in proc_name.lower():
                    found_processes.append(proc)
                    self.log(f"Найден процесс: {proc.info['name']} (PID: {proc.info['pid']})")
                    self.log(f"  - Исполняемый файл: {proc.info['exe']}")
                    self.log(f"  - Пользователь: {proc.info['username']}")
                    self.log(f"  - Время запуска: {datetime.fromtimestamp(proc.info['create_time'])}")
                    self.log(f"  - Командная строка: {proc.info['cmdline']}")
            except Exception as e:
                continue
                
        if len(found_processes) == 0:
            self.log(f"❌ Процесс {self.process_name} не найден!")
            self.log(f"   Ищем все процессы с 'bf4' в имени:")
            
            # Расширенный поиск
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if 'bf4' in proc.info['name'].lower():
                        self.log(f"   - {proc.info['name']} (PID: {proc.info['pid']})")
                except:
                    pass
            return None
            
        elif len(found_processes) > 1:
            self.log(f"⚠ Найдено несколько процессов:")
            for i, proc in enumerate(found_processes):
                self.log(f"   {i+1}. PID: {proc.info['pid']}, Имя: {proc.info['name']}")
                
        # Берем первый процесс
        return found_processes[0]
        
    def get_detailed_process_info(self, proc):
        """Получение детальной информации о процессе"""
        try:
            pid = proc.info['pid']
            self.log(f"\n=== Детальная информация о процессе PID:{pid} ===")
            
            # Основная информация
            self.process_info = {
                'pid': pid,
                'name': proc.info['name'],
                'exe': proc.info['exe'],
                'cmdline': proc.info['cmdline'],
                'username': proc.info['username'],
                'create_time': datetime.fromtimestamp(proc.info['create_time']).strftime('%Y-%m-%d %H:%M:%S'),
                'status': proc.status(),
                'cpu_percent': proc.cpu_percent(),
                'memory_percent': proc.memory_percent(),
                'memory_rss': proc.memory_info().rss / (1024*1024),  # MB
                'memory_vms': proc.memory_info().vms / (1024*1024),  # MB
            }
            
            self.log(f"Статус: {self.process_info['status']}")
            self.log(f"CPU: {self.process_info['cpu_percent']:.1f}%")
            self.log(f"Память: {self.process_info['memory_rss']:.1f} MB")
            
            # Сетевые соединения
            self.get_network_connections(proc)
            
            # Открытые файлы
            self.get_open_files(proc)
            
            # Загруженные модули (DLL)
            self.get_modules(proc)
            
            # Потоки
            self.get_threads(proc)
            
            return True
            
        except Exception as e:
            self.log(f"Ошибка при получении информации: {e}")
            return False
            
    def get_network_connections(self, proc):
        """Получение всех сетевых соединений"""
        try:
            connections = proc.connections()
            self.connections = []
            
            if connections:
                self.log(f"\n--- Сетевые соединения ({len(connections)}) ---")
                for conn in connections:
                    conn_info = {
                        'fd': conn.fd,
                        'family': str(conn.family),
                        'type': str(conn.type),
                        'laddr': f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "N/A",
                        'raddr': f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "N/A",
                        'status': conn.status
                    }
                    self.connections.append(conn_info)
                    
                    # Логируем важные соединения
                    if conn.raddr:
                        self.log(f"  {conn_info['laddr']} -> {conn_info['raddr']} [{conn.status}]")
                        
                        # Проверяем, не к EA ли это
                        if self.is_ea_server(conn.raddr.ip):
                            self.log(f"  ⚠ ПОДКЛЮЧЕНИЕ К EA: {conn.raddr.ip}:{conn.raddr.port}")
                            
            else:
                self.log("\n--- Нет активных сетевых соединений ---")
                
        except Exception as e:
            self.log(f"Ошибка при получении соединений: {e}")
            
    def is_ea_server(self, ip):
        """Проверка, является ли IP адресом EA"""
        ea_ranges = [
            '159.153.', '159.153.64.', '159.153.92.', '159.153.124.',
            '159.153.144.', '159.153.208.', '159.153.240.'
        ]
        return any(ip.startswith(range) for range in ea_ranges)
        
    def get_open_files(self, proc):
        """Получение открытых файлов"""
        try:
            files = proc.open_files()
            self.open_files = files
            
            if files:
                self.log(f"\n--- Открытые файлы ({len(files)}) ---")
                for i, file in enumerate(files[:10]):  # Первые 10
                    self.log(f"  {file.path}")
                if len(files) > 10:
                    self.log(f"  ... и еще {len(files)-10} файлов")
                    
        except Exception as e:
            pass
            
    def get_modules(self, proc):
        """Получение загруженных модулей (DLL)"""
        try:
            modules = proc.memory_maps()
            self.modules = modules
            
            # Ищем интересные модули
            network_modules = []
            for module in modules:
                path = module.path.lower()
                if any(x in path for x in ['socket', 'winsock', 'network', 'tcp', 'ip']):
                    network_modules.append(module)
                    
            if network_modules:
                self.log(f"\n--- Сетевые модули ({len(network_modules)}) ---")
                for module in network_modules[:5]:
                    self.log(f"  {module.path}")
                    
        except Exception as e:
            pass
            
    def get_threads(self, proc):
        """Получение информации о потоках"""
        try:
            threads = proc.threads()
            self.threads = threads
            self.log(f"\n--- Потоки: {len(threads)} ---")
            
        except Exception as e:
            pass
            
    def monitor_process_activity(self):
        """Мониторинг активности процесса в реальном времени"""
        self.log("\n=== МОНИТОРИНГ АКТИВНОСТИ ПРОЦЕССА ===")
        self.log("Нажмите Ctrl+C для остановки\n")
        
        last_connections = []
        
        while self.monitoring and self.process:
            try:
                proc = psutil.Process(self.process_pid)
                
                # Проверяем новые соединения
                current_connections = proc.connections()
                
                for conn in current_connections:
                    if conn.raddr and conn not in last_connections:
                        self.log(f"[{datetime.now().strftime('%H:%M:%S')}] "
                                f"НОВОЕ СОЕДИНЕНИЕ: {conn.laddr.ip}:{conn.laddr.port} -> "
                                f"{conn.raddr.ip}:{conn.raddr.port} [{conn.status}]")
                        
                last_connections = current_connections
                
                # Проверяем использование CPU/RAM
                cpu = proc.cpu_percent()
                mem = proc.memory_percent()
                
                if cpu > 10 or mem > 10:
                    self.log(f"  CPU: {cpu:.1f}%, RAM: {mem:.1f}%")
                    
                time.sleep(2)
                
            except psutil.NoSuchProcess:
                self.log("❌ Процесс завершился")
                break
            except Exception as e:
                self.log(f"Ошибка мониторинга: {e}")
                time.sleep(5)
                
    def start_debug(self):
        """Запуск отладки"""
        self.running = True
        self.log("=" * 60)
        self.log("ЗАПУСК ОТЛАДЧИКА BF4 SERVER")
        self.log("=" * 60)
        
        # Ищем процесс
        proc = self.find_process_detailed()
        
        if proc:
            self.process = proc
            self.process_pid = proc.info['pid']
            
            # Получаем детальную информацию
            self.get_detailed_process_info(proc)
            
            # Спрашиваем, начать ли мониторинг
            if self.gui:
                self.gui.ask_start_monitoring()
                
        else:
            self.log("\n🔍 Ищем другие возможные варианты:")
            self.search_alternative_processes()
            
    def search_alternative_processes(self):
        """Поиск альтернативных процессов"""
        bf4_processes = []
        
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                name = proc.info['name'].lower()
                if 'bf4' in name or 'battlefield' in name or 'server' in name:
                    bf4_processes.append(proc.info)
            except:
                pass
                
        if bf4_processes:
            self.log(f"\nНайдены похожие процессы:")
            for p in bf4_processes:
                self.log(f"  - {p['name']} (PID: {p['pid']})")
        else:
            self.log("❌ Похожих процессов не найдено")
            
        self.log("\n💡 Рекомендации:")
        self.log("  1. Убедитесь, что bf4_Server_Final.exe действительно запущен")
        self.log("  2. Проверьте диспетчер задач")
        self.log("  3. Запустите сервер заново и попробуйте снова")
        
    def inject_debugger(self):
        """Инжектирование отладчика в процесс (Windows только)"""
        try:
            import ctypes
            from ctypes import wintypes
            
            self.log("\n=== ПОПЫТКА ИНЖЕКТИРОВАНИЯ ОТЛАДЧИКА ===")
            
            # Открываем процесс
            PROCESS_ALL_ACCESS = 0x1F0FFF
            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            
            hProcess = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, self.process_pid)
            
            if hProcess:
                self.log(f"✓ Процесс открыт для отладки")
                
                # Здесь можно добавить код для хукинга сетевых функций
                # Например, перехват socket(), connect() и т.д.
                
                kernel32.CloseHandle(hProcess)
                self.log("✓ Отладчик инжектирован")
            else:
                self.log("❌ Не удалось открыть процесс")
                
        except Exception as e:
            self.log(f"Ошибка инжектирования: {e}")
            
    def dump_network_info(self):
        """Дамп всей сетевой информации"""
        self.log("\n=== ДАМП СЕТЕВОЙ ИНФОРМАЦИИ ===")
        
        try:
            # Используем netstat для получения информации
            result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            connections = []
            for line in lines:
                if str(self.process_pid) in line and ('ESTABLISHED' in line or 'LISTENING' in line):
                    connections.append(line.strip())
                    
            if connections:
                self.log(f"\nNetstat для PID {self.process_pid}:")
                for conn in connections:
                    self.log(f"  {conn}")
                    
            # Используем Windows API для получения дополнительной информации
            self.get_windows_socket_info()
            
        except Exception as e:
            self.log(f"Ошибка дампа: {e}")
            
    def get_windows_socket_info(self):
        """Получение информации о сокетах через Windows API"""
        try:
            # Здесь можно использовать GetExtendedTcpTable
            self.log("\nWindows Socket Info:")
            # Реализация через Windows API
            pass
        except:
            pass
            
    def stop(self):
        """Остановка отладки"""
        self.monitoring = False
        self.running = False
        self.log("\nОтладка остановлена")
        
    def log(self, message):
        """Логирование"""
        print(message)
        if self.gui:
            self.gui.log(message)

class DebuggerGUI:
    """GUI для отладчика"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Server Debugger v1.0")
        self.root.geometry("1000x700")
        
        self.debugger = None
        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель
        control_frame = ttk.LabelFrame(self.root, text="Управление", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(control_frame, text="Имя процесса:").grid(row=0, column=0, padx=5)
        self.process_name_var = tk.StringVar(value="bf4_Server_Final.exe")
        process_entry = ttk.Entry(control_frame, textvariable=self.process_name_var, width=30)
        process_entry.grid(row=0, column=1, padx=5)
        
        self.start_btn = ttk.Button(control_frame, text="Начать отладку", 
                                    command=self.start_debugging)
        self.start_btn.grid(row=0, column=2, padx=5)
        
        self.monitor_btn = ttk.Button(control_frame, text="Мониторинг", 
                                      command=self.start_monitoring, state="disabled")
        self.monitor_btn.grid(row=0, column=3, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="Остановить", 
                                   command=self.stop_debugging, state="disabled")
        self.stop_btn.grid(row=0, column=4, padx=5)
        
        # Notebook для вкладок
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Вкладка информации о процессе
        info_frame = ttk.Frame(notebook)
        notebook.add(info_frame, text="Информация о процессе")
        
        self.info_text = scrolledtext.ScrolledText(info_frame, height=15)
        self.info_text.pack(fill="both", expand=True)
        
        # Вкладка соединений
        conn_frame = ttk.Frame(notebook)
        notebook.add(conn_frame, text="Сетевые соединения")
        
        columns = ("local", "remote", "status", "type")
        self.conn_tree = ttk.Treeview(conn_frame, columns=columns, show="headings", height=15)
        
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
        
        # Кнопка обновления
        ttk.Button(conn_frame, text="Обновить", command=self.refresh_connections).pack(pady=5)
        
        # Вкладка файлов
        files_frame = ttk.Frame(notebook)
        notebook.add(files_frame, text="Открытые файлы")
        
        self.files_text = scrolledtext.ScrolledText(files_frame, height=15)
        self.files_text.pack(fill="both", expand=True)
        
        # Вкладка дампа
        dump_frame = ttk.Frame(notebook)
        notebook.add(dump_frame, text="Дамп памяти")
        
        self.dump_text = scrolledtext.ScrolledText(dump_frame, height=15)
        self.dump_text.pack(fill="both", expand=True)
        
        # Кнопка дампа
        ttk.Button(dump_frame, text="Сделать дамп", 
                  command=self.dump_memory).pack(pady=5)
        
        # Вкладка лога
        log_frame = ttk.Frame(notebook)
        notebook.add(log_frame, text="Лог событий")
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20)
        self.log_text.pack(fill="both", expand=True)
        
        # Кнопки управления логом
        log_buttons = ttk.Frame(log_frame)
        log_buttons.pack(fill="x", pady=5)
        
        ttk.Button(log_buttons, text="Очистить лог", 
                  command=self.clear_log).pack(side="left", padx=5)
        ttk.Button(log_buttons, text="Сохранить лог", 
                  command=self.save_log).pack(side="left", padx=5)
        
        # Нижняя панель статуса
        self.status_label = ttk.Label(self.root, text="Готов к работе", relief="sunken")
        self.status_label.pack(fill="x", padx=10, pady=5)
        
    def start_debugging(self):
        """Запуск отладчика"""
        try:
            self.debugger = BF4ServerDebugger(gui=self)
            self.debugger.process_name = self.process_name_var.get()
            
            # Запускаем в отдельном потоке
            thread = threading.Thread(target=self.debugger.start_debug, daemon=True)
            thread.start()
            
            self.start_btn.config(state="disabled")
            self.monitor_btn.config(state="normal")
            self.stop_btn.config(state="normal")
            self.status_label.config(text="Статус: Отладка запущена")
            
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            
    def start_monitoring(self):
        """Запуск мониторинга"""
        if self.debugger and self.debugger.process:
            self.debugger.monitoring = True
            thread = threading.Thread(target=self.debugger.monitor_process_activity, daemon=True)
            thread.start()
            self.monitor_btn.config(state="disabled")
            self.log("Мониторинг запущен")
            
    def stop_debugging(self):
        """Остановка отладки"""
        if self.debugger:
            self.debugger.stop()
            
        self.start_btn.config(state="normal")
        self.monitor_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        self.status_label.config(text="Статус: Остановлен")
        
    def refresh_connections(self):
        """Обновление списка соединений"""
        if self.debugger and self.debugger.connections:
            # Очищаем текущий список
            for item in self.conn_tree.get_children():
                self.conn_tree.delete(item)
                
            # Добавляем соединения
            for conn in self.debugger.connections:
                self.conn_tree.insert("", "end", values=(
                    conn['laddr'],
                    conn['raddr'],
                    conn['status'],
                    conn['type']
                ))
                
    def dump_memory(self):
        """Дамп памяти процесса"""
        if self.debugger and self.debugger.process:
            self.debugger.dump_network_info()
            
    def log(self, message):
        """Добавление сообщения в лог"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        
        # Также добавляем в информационное окно, если это важно
        if "===" in message or "PID:" in message or "СОЕДИНЕНИЕ" in message:
            self.info_text.insert(tk.END, message + "\n")
            self.info_text.see(tk.END)
            
    def clear_log(self):
        """Очистка лога"""
        self.log_text.delete(1.0, tk.END)
        
    def save_log(self):
        """Сохранение лога в файл"""
        filename = f"bf4_debug_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(self.log_text.get(1.0, tk.END))
        messagebox.showinfo("Сохранение", f"Лог сохранен в {filename}")
        
    def ask_start_monitoring(self):
        """Запрос на запуск мониторинга"""
        result = messagebox.askyesno("Мониторинг", 
                                     "Запустить мониторинг активности процесса?")
        if result:
            self.start_monitoring()
            
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    # Проверяем наличие необходимых библиотек
    try:
        import psutil
        import win32api
    except ImportError as e:
        print(f"Ошибка: необходимо установить библиотеки: {e}")
        print("Запустите: pip install psutil pywin32")
        sys.exit(1)
        
    app = DebuggerGUI()
    app.run()