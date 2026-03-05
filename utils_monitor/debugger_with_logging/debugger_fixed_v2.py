# debugger_fixed_v2.py
import psutil
import socket
import threading
import time
import os
import sys
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

class LoggingBF4Debugger:
    """Отладчик с сохранением логов в файл - ПОЛНОСТЬЮ ИСПРАВЛЕННАЯ ВЕРСИЯ"""
    
    def __init__(self, gui=None):
        self.gui = gui
        self.process_name = "bf4_Server_Final.exe"
        self.process = None
        self.process_pid = None
        self.running = False
        self.monitoring = False
        
        # Информация о процессе
        self.process_info = {
            'pid': 'N/A',
            'name': 'N/A',
            'exe': 'N/A',
            'cmdline': 'N/A',
            'status': 'N/A',
            'cpu_percent': 0.0,
            'memory_percent': 0.0,
            'memory_rss': 0.0,
            'connections': 0
        }
        
        # Создаем папку для логов если её нет
        self.log_dir = "bf4_debug_logs"
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
            
        # Создаем файл лога с временной меткой
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = os.path.join(self.log_dir, f"bf4_debug_{timestamp}.log")
        
        # Инициализируем файл лога
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write(f"BF4 Debug Log - Started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
        except Exception as e:
            print(f"Ошибка создания лог файла: {e}")
            
        self.log(f"✅ Лог будет сохраняться в: {self.log_file}")
        
    def log(self, message, to_gui=True, to_file=True):
        """Логирование с сохранением в файл"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        
        # Выводим в консоль
        print(log_msg)
        
        # Сохраняем в файл
        if to_file:
            try:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(log_msg + "\n")
            except Exception as e:
                print(f"Ошибка записи в лог файл: {e}")
                
        # Отправляем в GUI
        if to_gui and self.gui:
            try:
                self.gui.log(message)
            except Exception as e:
                print(f"Ошибка отправки в GUI: {e}")
                
    def find_process(self):
        """Поиск процесса по имени"""
        self.log(f"🔍 Поиск процесса: {self.process_name}")
        
        found_processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
            try:
                proc_name = proc.info['name'] if proc.info['name'] else ""
                if self.process_name.lower() in proc_name.lower():
                    found_processes.append(proc)
                    self.log(f"  ✅ Найден: {proc.info['name']} (PID: {proc.info['pid']})")
            except Exception as e:
                continue
                
        if not found_processes:
            self.log("  ❌ Процесс не найден!")
            self.log("  🔍 Поиск похожих процессов...")
            
            similar_found = False
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    name = proc.info['name'].lower() if proc.info['name'] else ""
                    if 'bf4' in name or 'battlefield' in name or 'server' in name:
                        self.log(f"    - {proc.info['name']} (PID: {proc.info['pid']})")
                        similar_found = True
                except Exception as e:
                    pass
                    
            if not similar_found:
                self.log("    ❌ Похожих процессов не найдено")
                
            return None
            
        return found_processes[0]
        
    def update_process_info(self, proc):
        """Обновление информации о процессе - ИСПРАВЛЕНО"""
        try:
            # Получаем информацию напрямую из объекта Process
            self.process_info['pid'] = proc.pid
            self.process_info['name'] = proc.name()
            try:
                self.process_info['exe'] = proc.exe()
            except:
                self.process_info['exe'] = "N/A"
            try:
                self.process_info['cmdline'] = ' '.join(proc.cmdline()) if proc.cmdline() else "N/A"
            except:
                self.process_info['cmdline'] = "N/A"
                
            self.process_info['status'] = proc.status()
            self.process_info['cpu_percent'] = proc.cpu_percent()
            self.process_info['memory_percent'] = proc.memory_percent()
            self.process_info['memory_rss'] = proc.memory_info().rss / (1024 * 1024)  # MB
            self.process_info['connections'] = len(proc.connections())
            
            return True
        except Exception as e:
            self.log(f"Ошибка обновления информации о процессе: {e}")
            return False
            
    def get_connections(self, proc):
        """Получение соединений"""
        try:
            connections = proc.connections()
            
            if connections:
                self.log(f"\n📡 Сетевые соединения ({len(connections)}):")
                
                for conn in connections:
                    laddr = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "N/A"
                    raddr = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "N/A"
                    
                    if conn.raddr:
                        # Определяем тип соединения
                        if self.is_ea_server(conn.raddr.ip):
                            marker = "🔴 EA SERVER"
                        elif conn.raddr.ip.startswith('127.'):
                            marker = "🟢 LOCALHOST"
                        elif conn.raddr.ip.startswith(('192.168.', '10.')):
                            marker = "🟡 LOCAL NETWORK"
                        else:
                            marker = "🟠 EXTERNAL"
                            
                        self.log(f"  {marker}: {laddr} -> {raddr} [{conn.status}]")
                    else:
                        self.log(f"  🟣 СЛУШАЕТ: {laddr}")
            else:
                self.log("\n📡 Нет активных соединений")
                
            return connections
            
        except Exception as e:
            self.log(f"❌ Ошибка получения соединений: {e}")
            return []
            
    def is_ea_server(self, ip):
        """Проверка на сервер EA"""
        ea_ips = ['159.153.', '204.244.', '208.76.']
        return any(ip.startswith(prefix) for prefix in ea_ips)
        
    def monitor_loop(self):
        """Цикл мониторинга"""
        self.log("\n🔍 ЗАПУСК МОНИТОРИНГА")
        self.log("Нажмите 'Остановить' для завершения\n")
        
        known_connections = set()
        last_connection_count = 0
        error_count = 0
        
        while self.monitoring and self.running:
            try:
                # Проверяем существование процесса
                if not self.process_pid or not psutil.pid_exists(self.process_pid):
                    self.log("❌ Процесс завершен, поиск нового...")
                    proc = self.find_process()
                    if proc:
                        self.process = proc
                        self.process_pid = proc.pid
                        self.update_process_info(proc)
                        error_count = 0
                    else:
                        time.sleep(2)
                        continue
                
                # Получаем объект процесса
                try:
                    proc = psutil.Process(self.process_pid)
                except psutil.NoSuchProcess:
                    self.log("❌ Процесс больше не существует")
                    self.process_pid = None
                    self.process = None
                    time.sleep(2)
                    continue
                
                # Обновляем информацию о процессе
                self.update_process_info(proc)
                
                # Получаем соединения
                try:
                    connections = proc.connections()
                except Exception as e:
                    self.log(f"❌ Ошибка получения соединений: {e}")
                    error_count += 1
                    if error_count > 5:
                        self.log("⚠ Слишком много ошибок, перезапуск мониторинга...")
                        error_count = 0
                        time.sleep(5)
                    continue
                
                # Сбрасываем счетчик ошибок при успехе
                error_count = 0
                
                # Проверяем новые соединения
                for conn in connections:
                    if conn.raddr:
                        conn_str = f"{conn.laddr.ip}:{conn.laddr.port}->{conn.raddr.ip}:{conn.raddr.port}"
                        
                        if conn_str not in known_connections:
                            known_connections.add(conn_str)
                            
                            # Определяем тип соединения
                            if self.is_ea_server(conn.raddr.ip):
                                conn_type = "🔴 EA SERVER"
                            elif conn.raddr.ip.startswith('127.'):
                                conn_type = "🟢 LOCALHOST"
                            elif conn.raddr.ip.startswith(('192.168.', '10.')):
                                conn_type = "🟡 LOCAL NETWORK"
                            else:
                                conn_type = "🟠 EXTERNAL"
                                
                            self.log(f"{conn_type}: {conn.laddr.ip}:{conn.laddr.port} -> {conn.raddr.ip}:{conn.raddr.port} [{conn.status}]")
                            
                # Логируем изменение количества соединений
                if len(connections) != last_connection_count:
                    self.log(f"📊 Всего соединений: {len(connections)}")
                    last_connection_count = len(connections)
                            
                time.sleep(1)
                
            except Exception as e:
                self.log(f"❌ Критическая ошибка мониторинга: {e}")
                error_count += 1
                if error_count > 3:
                    self.log("⚠ Слишком много критических ошибок, мониторинг остановлен")
                    break
                time.sleep(3)
                
        self.log("\n🛑 Мониторинг завершен")
                
    def start(self):
        """Запуск"""
        self.running = True
        self.log("=" * 60)
        self.log("ЗАПУСК ОТЛАДЧИКА BF4 SERVER")
        self.log("=" * 60)
        
        proc = self.find_process()
        if proc:
            self.process = proc
            self.process_pid = proc.pid
            self.update_process_info(proc)
            self.get_connections(proc)
            self.log(f"\n✅ Готов к работе. Лог сохраняется в: {self.log_file}")
        else:
            self.log("\n💡 Совет: Запустите сервер и нажмите 'Обновить'")
            
    def stop(self):
        """Остановка"""
        self.monitoring = False
        self.running = False
        self.log("\n🛑 Отладка остановлена")
        self.log(f"📁 Лог сохранен в: {self.log_file}")

class DebuggerGUI:
    """GUI для отладчика"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Server Debugger with Logging - Fixed v2")
        self.root.geometry("1000x650")
        
        self.debugger = None
        self.connection_items = []
        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель
        control_frame = ttk.LabelFrame(self.root, text="Управление", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(control_frame, text="Процесс:").grid(row=0, column=0, padx=5, sticky="w")
        self.process_name_var = tk.StringVar(value="bf4_Server_Final.exe")
        process_entry = ttk.Entry(control_frame, textvariable=self.process_name_var, width=30)
        process_entry.grid(row=0, column=1, padx=5, sticky="w")
        
        self.start_btn = ttk.Button(control_frame, text="▶ Начать отладку", 
                                    command=self.start_debugging)
        self.start_btn.grid(row=0, column=2, padx=5)
        
        self.monitor_btn = ttk.Button(control_frame, text="🔍 Мониторинг", 
                                      command=self.start_monitoring, state="disabled")
        self.monitor_btn.grid(row=0, column=3, padx=5)
        
        self.refresh_btn = ttk.Button(control_frame, text="🔄 Обновить", 
                                      command=self.refresh, state="disabled")
        self.refresh_btn.grid(row=0, column=4, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="⏹ Остановить", 
                                   command=self.stop_debugging, state="disabled")
        self.stop_btn.grid(row=0, column=5, padx=5)
        
        # Информация о логе
        log_info_frame = ttk.Frame(control_frame)
        log_info_frame.grid(row=1, column=0, columnspan=6, pady=5, sticky="ew")
        
        self.log_path_label = ttk.Label(log_info_frame, text="Лог файл: не создан", foreground="blue")
        self.log_path_label.pack(side="left")
        
        ttk.Button(log_info_frame, text="📁 Открыть папку с логами", 
                  command=self.open_log_folder).pack(side="right", padx=5)
        
        # Информация о процессе
        info_frame = ttk.LabelFrame(self.root, text="Информация о процессе", padding=10)
        info_frame.pack(fill="x", padx=10, pady=5)
        
        # Создаем сетку для информации
        self.info_labels = {}
        info_keys = [
            ('pid', 'PID:'),
            ('name', 'Имя:'),
            ('status', 'Статус:'),
            ('cpu_percent', 'CPU:'),
            ('memory_percent', 'RAM:'),
            ('connections', 'Соединений:')
        ]
        
        for i, (key, label) in enumerate(info_keys):
            row = i // 2
            col = i % 2
            ttk.Label(info_frame, text=label, font=('Arial', 9, 'bold')).grid(row=row, column=col*2, padx=5, pady=2, sticky="w")
            self.info_labels[key] = ttk.Label(info_frame, text="N/A")
            self.info_labels[key].grid(row=row, column=col*2+1, padx=5, pady=2, sticky="w")
            
        # Добавляем путь к исполняемому файлу в отдельную строку
        ttk.Label(info_frame, text="Путь:", font=('Arial', 9, 'bold')).grid(row=2, column=0, padx=5, pady=2, sticky="w")
        self.info_labels['exe'] = ttk.Label(info_frame, text="N/A", wraplength=700)
        self.info_labels['exe'].grid(row=2, column=1, columnspan=3, padx=5, pady=2, sticky="w")
        
        # Соединения
        conn_frame = ttk.LabelFrame(self.root, text="Сетевые соединения", padding=10)
        conn_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Создаем таблицу
        columns = ("time", "type", "local", "remote", "status")
        self.conn_tree = ttk.Treeview(conn_frame, columns=columns, show="headings", height=10)
        
        self.conn_tree.heading("time", text="Время")
        self.conn_tree.heading("type", text="Тип")
        self.conn_tree.heading("local", text="Локальный адрес")
        self.conn_tree.heading("remote", text="Удаленный адрес")
        self.conn_tree.heading("status", text="Статус")
        
        self.conn_tree.column("time", width=80)
        self.conn_tree.column("type", width=100)
        self.conn_tree.column("local", width=180)
        self.conn_tree.column("remote", width=180)
        self.conn_tree.column("status", width=100)
        
        # Добавляем скроллбары
        vsb = ttk.Scrollbar(conn_frame, orient="vertical", command=self.conn_tree.yview)
        hsb = ttk.Scrollbar(conn_frame, orient="horizontal", command=self.conn_tree.xview)
        self.conn_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.conn_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        conn_frame.grid_rowconfigure(0, weight=1)
        conn_frame.grid_columnconfigure(0, weight=1)
        
        # Кнопки управления соединениями
        conn_buttons = ttk.Frame(conn_frame)
        conn_buttons.grid(row=2, column=0, pady=5)
        
        ttk.Button(conn_buttons, text="🧹 Очистить список", 
                  command=self.clear_connections).pack(side="left", padx=5)
        ttk.Button(conn_buttons, text="📋 Копировать выделенное", 
                  command=self.copy_selected).pack(side="left", padx=5)
        
        # Лог
        log_frame = ttk.LabelFrame(self.root, text="Лог событий", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8)
        self.log_text.pack(fill="both", expand=True)
        
        # Кнопки управления логом
        log_buttons = ttk.Frame(log_frame)
        log_buttons.pack(fill="x", pady=5)
        
        ttk.Button(log_buttons, text="🧹 Очистить лог", 
                  command=self.clear_log).pack(side="left", padx=5)
        ttk.Button(log_buttons, text="💾 Сохранить лог в файл", 
                  command=self.save_log).pack(side="left", padx=5)
        ttk.Button(log_buttons, text="📋 Копировать всё", 
                  command=self.copy_log).pack(side="left", padx=5)
        
        # Статус
        self.status_label = ttk.Label(self.root, text="Готов к работе", relief="sunken")
        self.status_label.pack(fill="x", padx=10, pady=5)
        
    def start_debugging(self):
        """Запуск отладчика"""
        try:
            self.debugger = LoggingBF4Debugger(gui=self)
            self.debugger.process_name = self.process_name_var.get()
            
            # Запускаем в потоке
            thread = threading.Thread(target=self.debugger.start, daemon=True)
            thread.start()
            
            self.start_btn.config(state="disabled")
            self.monitor_btn.config(state="normal")
            self.refresh_btn.config(state="normal")
            self.stop_btn.config(state="normal")
            
            # Показываем путь к логу
            if self.debugger and self.debugger.log_file:
                self.log_path_label.config(text=f"Лог файл: {self.debugger.log_file}")
                
            self.status_label.config(text="Статус: Отладка запущена")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить отладчик:\n{str(e)}")
            
    def start_monitoring(self):
        """Запуск мониторинга"""
        if self.debugger:
            self.debugger.monitoring = True
            thread = threading.Thread(target=self.debugger.monitor_loop, daemon=True)
            thread.start()
            self.monitor_btn.config(state="disabled")
            self.log("✅ Мониторинг запущен")
            
    def refresh(self):
        """Обновление информации"""
        if self.debugger and self.debugger.process:
            self.debugger.get_connections(self.debugger.process)
            self.update_process_info_display()
            
    def update_process_info_display(self):
        """Обновление отображения информации о процессе"""
        if self.debugger and self.debugger.process_info:
            for key, label in self.info_labels.items():
                value = self.debugger.process_info.get(key, "N/A")
                if key == 'cpu_percent':
                    label.config(text=f"{value:.1f}%")
                elif key == 'memory_percent':
                    label.config(text=f"{value:.1f}%")
                elif key == 'memory_rss':
                    label.config(text=f"{value:.1f} MB")
                else:
                    label.config(text=str(value))
                    
    def stop_debugging(self):
        """Остановка"""
        if self.debugger:
            self.debugger.stop()
            
        self.start_btn.config(state="normal")
        self.monitor_btn.config(state="disabled")
        self.refresh_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        self.status_label.config(text="Статус: Остановлен")
        
    def log(self, message):
        """Добавление в лог GUI"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        
        # Обновляем информацию о процессе
        self.update_process_info_display()
        
        # Если это сообщение о новом соединении, добавляем в таблицу
        if "->" in message and any(x in message for x in ["🔴", "🟢", "🟡", "🟠"]):
            self.add_connection_to_tree(message)
            
    def add_connection_to_tree(self, message):
        """Добавление соединения в дерево"""
        try:
            import re
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            # Определяем тип
            if "🔴" in message:
                conn_type = "EA SERVER"
            elif "🟢" in message:
                conn_type = "LOCALHOST"
            elif "🟡" in message:
                conn_type = "LOCAL NET"
            elif "🟠" in message:
                conn_type = "EXTERNAL"
            else:
                conn_type = "UNKNOWN"
                
            # Извлекаем адреса
            match = re.search(r'(\d+\.\d+\.\d+\.\d+:\d+)\s*->\s*(\d+\.\d+\.\d+\.\d+:\d+)\s*\[(.*?)\]', message)
            if match:
                local, remote, status = match.groups()
                # Вставляем в начало
                self.conn_tree.insert("", 0, values=(timestamp, conn_type, local, remote, status))
                
                # Ограничиваем количество записей до 100
                if len(self.conn_tree.get_children()) > 100:
                    last_item = self.conn_tree.get_children()[-1]
                    self.conn_tree.delete(last_item)
                    
        except Exception as e:
            pass
            
    def clear_connections(self):
        """Очистка списка соединений"""
        for item in self.conn_tree.get_children():
            self.conn_tree.delete(item)
            
    def copy_selected(self):
        """Копирование выделенной строки"""
        selected = self.conn_tree.selection()
        if selected:
            values = self.conn_tree.item(selected[0])['values']
            text = "\t".join(str(v) for v in values)
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            
    def clear_log(self):
        """Очистка лога"""
        self.log_text.delete(1.0, tk.END)
        
    def save_log(self):
        """Сохранение лога в файл"""
        from tkinter import filedialog
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.get(1.0, tk.END))
                messagebox.showinfo("Сохранение", f"Лог сохранен в {filename}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить лог:\n{str(e)}")
            
    def copy_log(self):
        """Копирование лога в буфер обмена"""
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log_text.get(1.0, tk.END))
        messagebox.showinfo("Копирование", "Лог скопирован в буфер обмена")
        
    def open_log_folder(self):
        """Открытие папки с логами"""
        if self.debugger and os.path.exists(self.debugger.log_dir):
            os.startfile(self.debugger.log_dir)
        else:
            messagebox.showinfo("Информация", "Папка с логами еще не создана")
            
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    # Проверяем наличие psutil
    try:
        import psutil
        print(f"✅ psutil версия: {psutil.__version__}")
    except ImportError:
        print("❌ Ошибка: не установлен psutil")
        print("Установите: pip install psutil")
        sys.exit(1)
        
    print("✅ Запуск исправленного отладчика v2...")
    app = DebuggerGUI()
    app.run()