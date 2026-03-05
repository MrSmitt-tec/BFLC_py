# main.py
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import json
import os
from datetime import datetime

from server import BlazeServer
from storage.file_storage import UserStorage, ServerStorage
from utils.logger import setup_logger

class MasterServerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Custom Master Server v1.0")
        self.root.geometry("800x600")
        
        # Серверные компоненты
        self.server = None
        self.server_thread = None
        self.is_running = False
        
        # Настройка логирования
        self.logger = setup_logger('master_server')
        
        # Загружаем конфигурацию
        self.load_config()
        
        # Создаем интерфейс
        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель с настройками
        control_frame = ttk.LabelFrame(self.root, text="Управление сервером", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        # Поле для порта
        ttk.Label(control_frame, text="Порт:").grid(row=0, column=0, padx=5)
        self.port_var = tk.StringVar(value="9946")  # Стандартный порт Blaze
        port_entry = ttk.Entry(control_frame, textvariable=self.port_var, width=10)
        port_entry.grid(row=0, column=1, padx=5)
        
        # Кнопки управления
        self.start_btn = ttk.Button(control_frame, text="Запустить сервер", 
                                    command=self.start_server)
        self.start_btn.grid(row=0, column=2, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="Остановить сервер", 
                                   command=self.stop_server, state="disabled")
        self.stop_btn.grid(row=0, column=3, padx=5)
        
        # Статус сервера
        self.status_label = ttk.Label(control_frame, text="Статус: Остановлен", 
                                      foreground="red")
        self.status_label.grid(row=0, column=4, padx=20)
        
        # Панель с зарегистрированными серверами
        servers_frame = ttk.LabelFrame(self.root, text="Активные игровые серверы", padding=10)
        servers_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Таблица серверов
        columns = ("name", "ip", "port", "players", "map", "gamemode")
        self.servers_tree = ttk.Treeview(servers_frame, columns=columns, show="headings", height=5)
        
        # Заголовки
        self.servers_tree.heading("name", text="Название")
        self.servers_tree.heading("ip", text="IP")
        self.servers_tree.heading("port", text="Порт")
        self.servers_tree.heading("players", text="Игроки")
        self.servers_tree.heading("map", text="Карта")
        self.servers_tree.heading("gamemode", text="Режим")
        
        # Настройка ширины колонок
        self.servers_tree.column("name", width=200)
        self.servers_tree.column("ip", width=120)
        self.servers_tree.column("port", width=60)
        self.servers_tree.column("players", width=60)
        self.servers_tree.column("map", width=150)
        self.servers_tree.column("gamemode", width=100)
        
        # Скроллбар для таблицы
        scrollbar = ttk.Scrollbar(servers_frame, orient="vertical", command=self.servers_tree.yview)
        self.servers_tree.configure(yscrollcommand=scrollbar.set)
        
        self.servers_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Кнопка обновления списка серверов
        ttk.Button(servers_frame, text="Обновить список", 
                  command=self.refresh_servers_list).pack(pady=5)
        
        # Панель с логами
        log_frame = ttk.LabelFrame(self.root, text="Лог событий", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Текстовое поле для лога
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10)
        self.log_text.pack(fill="both", expand=True)
        
        # Кнопки управления логом
        log_buttons = ttk.Frame(log_frame)
        log_buttons.pack(fill="x", pady=5)
        
        ttk.Button(log_buttons, text="Очистить лог", 
                  command=self.clear_log).pack(side="left", padx=5)
        ttk.Button(log_buttons, text="Сохранить лог", 
                  command=self.save_log).pack(side="left", padx=5)
        
        # Нижняя панель статуса
        self.footer_label = ttk.Label(self.root, text="Готов к работе", relief="sunken")
        self.footer_label.pack(fill="x", padx=10, pady=5)
        
    def start_server(self):
        """Запуск сервера в отдельном потоке"""
        try:
            port = int(self.port_var.get())
            
            # Создаем и запускаем сервер
            self.server = BlazeServer(host="0.0.0.0", port=port, gui=self)
            
            self.server_thread = threading.Thread(target=self.server.start, daemon=True)
            self.server_thread.start()
            
            self.is_running = True
            self.status_label.config(text="Статус: Запущен", foreground="green")
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            
            self.log("Сервер запущен на порту {}".format(port))
            self.footer_label.config(text="Сервер запущен")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить сервер: {e}")
            
    def stop_server(self):
        """Остановка сервера"""
        if self.server:
            self.server.stop()
            self.is_running = False
            self.status_label.config(text="Статус: Остановлен", foreground="red")
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
            
            self.log("Сервер остановлен")
            self.footer_label.config(text="Сервер остановлен")
            
    def log(self, message):
        """Добавление сообщения в лог"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        # Добавляем в GUI
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)  # Автопрокрутка вниз
        
        # Также пишем в файл лога
        if hasattr(self, 'logger'):
            self.logger.info(message)
            
    def clear_log(self):
        """Очистка лога"""
        self.log_text.delete(1.0, tk.END)
        
    def save_log(self):
        """Сохранение лога в файл"""
        filename = f"bf4_master_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(self.log_text.get(1.0, tk.END))
        messagebox.showinfo("Сохранение", f"Лог сохранен в {filename}")
        
    def refresh_servers_list(self):
        """Обновление списка серверов"""
        if self.server and self.server.game_servers:
            # Очищаем текущий список
            for item in self.servers_tree.get_children():
                self.servers_tree.delete(item)
            
            # Добавляем серверы
            for server in self.server.game_servers.values():
                self.servers_tree.insert("", "end", values=(
                    server.get('name', 'Unknown'),
                    server.get('ip', '0.0.0.0'),
                    server.get('port', 25200),
                    f"{server.get('current_players', 0)}/{server.get('max_players', 32)}",
                    server.get('map', 'Unknown'),
                    server.get('gamemode', 'Unknown')
                ))
                
    def load_config(self):
        """Загрузка конфигурации"""
        if os.path.exists('config.json'):
            with open('config.json', 'r') as f:
                config = json.load(f)
                if 'port' in config:
                    self.port_var = tk.StringVar(value=str(config['port']))
                else:
                    self.port_var = tk.StringVar(value="9946")
        else:
            self.port_var = tk.StringVar(value="9946")
            
    def run(self):
        """Запуск GUI"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()
        
    def on_closing(self):
        """Обработка закрытия окна"""
        if self.is_running:
            self.stop_server()
        self.root.destroy()

if __name__ == "__main__":
    app = MasterServerGUI()
    app.run()