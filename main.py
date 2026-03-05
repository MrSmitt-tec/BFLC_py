# main.py (обновленная версия с FESL)
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import json
import os
from datetime import datetime

from server import BlazeServer
from fesl_server import FESLServer
from storage.file_storage import UserStorage, ServerStorage
from utils.logger import setup_logger

class MasterServerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Custom Master Server v2.0 (Blaze + FESL)")
        self.root.geometry("900x700")
        
        # Серверные компоненты
        self.blaze_server = None
        self.fesl_server = None
        self.blaze_thread = None
        self.fesl_thread = None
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
        
        # Поля для портов
        ttk.Label(control_frame, text="Blaze порт:").grid(row=0, column=0, padx=5, sticky="w")
        self.blaze_port_var = tk.StringVar(value="9946")
        blaze_port_entry = ttk.Entry(control_frame, textvariable=self.blaze_port_var, width=10)
        blaze_port_entry.grid(row=0, column=1, padx=5, sticky="w")
        
        ttk.Label(control_frame, text="FESL порт:").grid(row=0, column=2, padx=5, sticky="w")
        self.fesl_port_var = tk.StringVar(value="18300")
        fesl_port_entry = ttk.Entry(control_frame, textvariable=self.fesl_port_var, width=10)
        fesl_port_entry.grid(row=0, column=3, padx=5, sticky="w")
        
        # Кнопки управления
        self.start_btn = ttk.Button(control_frame, text="Запустить сервер", 
                                    command=self.start_server)
        self.start_btn.grid(row=0, column=4, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="Остановить сервер", 
                                   command=self.stop_server, state="disabled")
        self.stop_btn.grid(row=0, column=5, padx=5)
        
        # Статус сервера
        self.status_label = ttk.Label(control_frame, text="Статус: Остановлен", 
                                      foreground="red")
        self.status_label.grid(row=0, column=6, padx=20)
        
        # Notebook для вкладок
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Вкладка с серверами
        servers_frame = ttk.Frame(notebook)
        notebook.add(servers_frame, text="Игровые серверы")
        
        # Таблица серверов
        columns = ("id", "name", "ip", "port", "players", "map", "gamemode", "status")
        self.servers_tree = ttk.Treeview(servers_frame, columns=columns, show="headings", height=10)
        
        # Заголовки
        self.servers_tree.heading("id", text="ID")
        self.servers_tree.heading("name", text="Название")
        self.servers_tree.heading("ip", text="IP")
        self.servers_tree.heading("port", text="Порт")
        self.servers_tree.heading("players", text="Игроки")
        self.servers_tree.heading("map", text="Карта")
        self.servers_tree.heading("gamemode", text="Режим")
        self.servers_tree.heading("status", text="Статус")
        
        # Настройка ширины колонок
        self.servers_tree.column("id", width=50)
        self.servers_tree.column("name", width=200)
        self.servers_tree.column("ip", width=120)
        self.servers_tree.column("port", width=60)
        self.servers_tree.column("players", width=60)
        self.servers_tree.column("map", width=150)
        self.servers_tree.column("gamemode", width=100)
        self.servers_tree.column("status", width=80)
        
        # Скроллбар для таблицы
        scrollbar = ttk.Scrollbar(servers_frame, orient="vertical", command=self.servers_tree.yview)
        self.servers_tree.configure(yscrollcommand=scrollbar.set)
        
        self.servers_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Кнопки управления серверами
        server_buttons = ttk.Frame(servers_frame)
        server_buttons.pack(fill="x", pady=5)
        
        ttk.Button(server_buttons, text="Обновить список", 
                  command=self.refresh_servers_list).pack(side="left", padx=5)
        ttk.Button(server_buttons, text="Очистить неактивные", 
                  command=self.cleanup_inactive_servers).pack(side="left", padx=5)
        
        # Вкладка с пользователями
        users_frame = ttk.Frame(notebook)
        notebook.add(users_frame, text="Пользователи")
        
        # Таблица пользователей
        user_columns = ("username", "persona_id", "email", "country", "last_login")
        self.users_tree = ttk.Treeview(users_frame, columns=user_columns, show="headings", height=10)
        
        self.users_tree.heading("username", text="Логин")
        self.users_tree.heading("persona_id", text="Persona ID")
        self.users_tree.heading("email", text="Email")
        self.users_tree.heading("country", text="Страна")
        self.users_tree.heading("last_login", text="Последний вход")
        
        self.users_tree.column("username", width=120)
        self.users_tree.column("persona_id", width=80)
        self.users_tree.column("email", width=200)
        self.users_tree.column("country", width=60)
        self.users_tree.column("last_login", width=150)
        
        users_scrollbar = ttk.Scrollbar(users_frame, orient="vertical", command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=users_scrollbar.set)
        
        self.users_tree.pack(side="left", fill="both", expand=True)
        users_scrollbar.pack(side="right", fill="y")
        
        # Кнопки управления пользователями
        user_buttons = ttk.Frame(users_frame)
        user_buttons.pack(fill="x", pady=5)
        
        ttk.Button(user_buttons, text="Обновить список", 
                  command=self.refresh_users_list).pack(side="left", padx=5)
        ttk.Button(user_buttons, text="Добавить тестового", 
                  command=self.add_test_user).pack(side="left", padx=5)
        
        # Вкладка с логами
        log_frame = ttk.Frame(notebook)
        notebook.add(log_frame, text="Лог событий")
        
        # Текстовое поле для лога
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20)
        self.log_text.pack(fill="both", expand=True)
        
        # Кнопки управления логом
        log_buttons = ttk.Frame(log_frame)
        log_buttons.pack(fill="x", pady=5)
        
        ttk.Button(log_buttons, text="Очистить лог", 
                  command=self.clear_log).pack(side="left", padx=5)
        ttk.Button(log_buttons, text="Сохранить лог", 
                  command=self.save_log).pack(side="left", padx=5)
        
        # Вкладка с настройками
        settings_frame = ttk.Frame(notebook)
        notebook.add(settings_frame, text="Настройки")
        
        # Настройки аутентификации
        auth_frame = ttk.LabelFrame(settings_frame, text="Аутентификация", padding=10)
        auth_frame.pack(fill="x", padx=10, pady=5)
        
        self.require_auth_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(auth_frame, text="Требовать аутентификацию", 
                       variable=self.require_auth_var).pack(anchor="w")
        
        self.auto_create_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(auth_frame, text="Автосоздание аккаунтов", 
                       variable=self.auto_create_var).pack(anchor="w")
        
        # Настройки сервера
        server_settings = ttk.LabelFrame(settings_frame, text="Параметры сервера", padding=10)
        server_settings.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(server_settings, text="Таймаут heartbeat (сек):").grid(row=0, column=0, padx=5, sticky="w")
        self.heartbeat_timeout_var = tk.StringVar(value="30")
        ttk.Entry(server_settings, textvariable=self.heartbeat_timeout_var, width=10).grid(row=0, column=1, padx=5)
        
        ttk.Label(server_settings, text="Макс. серверов:").grid(row=1, column=0, padx=5, sticky="w")
        self.max_servers_var = tk.StringVar(value="100")
        ttk.Entry(server_settings, textvariable=self.max_servers_var, width=10).grid(row=1, column=1, padx=5)
        
        # Кнопка сохранения настроек
        ttk.Button(settings_frame, text="Сохранить настройки", 
                  command=self.save_config).pack(pady=10)
        
        # Нижняя панель статуса
        self.footer_label = ttk.Label(self.root, text="Готов к работе", relief="sunken")
        self.footer_label.pack(fill="x", padx=10, pady=5)
        
    def start_server(self):
        """Запуск обоих серверов в отдельных потоках"""
        try:
            blaze_port = int(self.blaze_port_var.get())
            fesl_port = int(self.fesl_port_var.get())
            
            # Создаем Blaze сервер
            self.blaze_server = BlazeServer(host="0.0.0.0", port=blaze_port, gui=self)
            
            # Создаем FESL сервер с ссылкой на Blaze сервер
            self.fesl_server = FESLServer(host="0.0.0.0", port=fesl_port, master_server=self.blaze_server)
            
            # Запускаем в потоках
            self.blaze_thread = threading.Thread(target=self.blaze_server.start, daemon=True)
            self.fesl_thread = threading.Thread(target=self.fesl_server.start, daemon=True)
            
            self.blaze_thread.start()
            self.fesl_thread.start()
            
            self.is_running = True
            self.status_label.config(text="Статус: Запущен (Blaze + FESL)", foreground="green")
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            
            self.log("Серверы запущены:")
            self.log(f"  - Blaze на порту {blaze_port}")
            self.log(f"  - FESL на порту {fesl_port}")
            self.footer_label.config(text="Серверы запущены")
            
            # Обновляем списки
            self.refresh_users_list()
            self.refresh_servers_list()
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить серверы: {e}")
            
    def stop_server(self):
        """Остановка серверов"""
        if self.blaze_server:
            self.blaze_server.stop()
        if self.fesl_server:
            self.fesl_server.stop()
            
        self.is_running = False
        self.status_label.config(text="Статус: Остановлен", foreground="red")
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        
        self.log("Серверы остановлены")
        self.footer_label.config(text="Серверы остановлены")
        
    def log(self, message):
        """Добавление сообщения в лог"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        # Добавляем в GUI
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
        # Также пишем в файл лога
        if hasattr(self, 'logger'):
            self.logger.info(message)
            
    def refresh_servers_list(self):
        """Обновление списка серверов"""
        # Очищаем текущий список
        for item in self.servers_tree.get_children():
            self.servers_tree.delete(item)
        
        # Собираем серверы из обоих источников
        servers = {}
        
        if self.blaze_server and hasattr(self.blaze_server, 'game_servers'):
            servers.update(self.blaze_server.game_servers)
            
        if self.fesl_server and hasattr(self.fesl_server, 'game_servers'):
            servers.update(self.fesl_server.game_servers)
        
        # Добавляем серверы в таблицу
        for server_id, server in servers.items():
            # Проверяем активность
            status = "Активен"
            if 'last_heartbeat' in server:
                last = datetime.fromisoformat(server['last_heartbeat'])
                if (datetime.now() - last).seconds > 60:
                    status = "Неактивен"
                    
            self.servers_tree.insert("", "end", values=(
                server_id[:8] if len(server_id) > 8 else server_id,
                server.get('name', 'Unknown'),
                server.get('ip', '0.0.0.0'),
                server.get('port', 25200),
                f"{server.get('current_players', 0)}/{server.get('max_players', 32)}",
                server.get('map', 'Unknown'),
                server.get('gamemode', 'Unknown'),
                status
            ))
            
    def refresh_users_list(self):
        """Обновление списка пользователей"""
        # Очищаем текущий список
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
            
        if self.blaze_server and hasattr(self.blaze_server, 'handlers'):
            auth_handler = self.blaze_server.handlers.get('Authentication')
            if auth_handler and hasattr(auth_handler, 'users'):
                for username, user_data in auth_handler.users.items():
                    self.users_tree.insert("", "end", values=(
                        username,
                        user_data.get('persona_id', ''),
                        user_data.get('email', ''),
                        user_data.get('country', ''),
                        user_data.get('last_login', 'Никогда')
                    ))
                    
    def add_test_user(self):
        """Добавление тестового пользователя"""
        if self.blaze_server and hasattr(self.blaze_server, 'handlers'):
            auth_handler = self.blaze_server.handlers.get('Authentication')
            if auth_handler:
                import random
                test_num = random.randint(1000, 9999)
                username = f"testuser{test_num}"
                password = "test123"
                
                auth_handler.users[username] = {
                    "password": auth_handler.hash_password(password),
                    "persona_id": 1000 + len(auth_handler.users) + 1,
                    "profile_id": 2000 + len(auth_handler.users) + 1,
                    "email": f"{username}@example.com",
                    "country": "RU",
                    "language": "ru",
                    "created": datetime.now().isoformat(),
                    "last_login": None
                }
                auth_handler.save_users()
                self.refresh_users_list()
                self.log(f"Добавлен тестовый пользователь: {username} / {password}")
                
    def cleanup_inactive_servers(self):
        """Очистка неактивных серверов"""
        removed = 0
        
        if self.fesl_server:
            # Проверяем по heartbeat
            inactive = []
            for server_id, server in self.fesl_server.game_servers.items():
                if 'last_heartbeat' in server:
                    last = datetime.fromisoformat(server['last_heartbeat'])
                    if (datetime.now() - last).seconds > int(self.heartbeat_timeout_var.get()):
                        inactive.append(server_id)
                        
            for server_id in inactive:
                del self.fesl_server.game_servers[server_id]
                if self.blaze_server and server_id in self.blaze_server.game_servers:
                    del self.blaze_server.game_servers[server_id]
                removed += 1
                
        if removed > 0:
            self.log(f"Удалено неактивных серверов: {removed}")
            self.refresh_servers_list()
            
    def clear_log(self):
        """Очистка лога"""
        self.log_text.delete(1.0, tk.END)
        
    def save_log(self):
        """Сохранение лога в файл"""
        filename = f"bf4_master_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(self.log_text.get(1.0, tk.END))
        messagebox.showinfo("Сохранение", f"Лог сохранен в {filename}")
        
    def load_config(self):
        """Загрузка конфигурации"""
        if os.path.exists('config.json'):
            with open('config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
                self.blaze_port_var = tk.StringVar(value=str(config.get('blaze_port', 9946)))
                self.fesl_port_var = tk.StringVar(value=str(config.get('fesl_port', 18300)))
                self.require_auth_var = tk.BooleanVar(value=config.get('require_auth', True))
                self.auto_create_var = tk.BooleanVar(value=config.get('auto_create', False))
                self.heartbeat_timeout_var = tk.StringVar(value=str(config.get('heartbeat_timeout', 30)))
                self.max_servers_var = tk.StringVar(value=str(config.get('max_servers', 100)))
        else:
            self.blaze_port_var = tk.StringVar(value="9946")
            self.fesl_port_var = tk.StringVar(value="18300")
            self.require_auth_var = tk.BooleanVar(value=True)
            self.auto_create_var = tk.BooleanVar(value=False)
            self.heartbeat_timeout_var = tk.StringVar(value="30")
            self.max_servers_var = tk.StringVar(value="100")
            
    def save_config(self):
        """Сохранение конфигурации"""
        config = {
            'blaze_port': int(self.blaze_port_var.get()),
            'fesl_port': int(self.fesl_port_var.get()),
            'require_auth': self.require_auth_var.get(),
            'auto_create': self.auto_create_var.get(),
            'heartbeat_timeout': int(self.heartbeat_timeout_var.get()),
            'max_servers': int(self.max_servers_var.get())
        }
        
        with open('config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4)
            
        self.log("Настройки сохранены")
        messagebox.showinfo("Сохранение", "Настройки сохранены")
        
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