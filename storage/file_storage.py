# storage/file_storage.py
import json
import os
from datetime import datetime

class UserStorage:
    """Хранение пользователей в JSON файле"""
    
    def __init__(self, filename="users.json"):
        self.filename = filename
        self.users = {}
        self.load()
        
    def load(self):
        """Загрузка пользователей"""
        if os.path.exists(self.filename):
            with open(self.filename, 'r', encoding='utf-8') as f:
                self.users = json.load(f)
        else:
            # Создаем тестового пользователя
            self.users = {
                "test": {
                    "password": "test123",
                    "persona_id": 1001,
                    "created": datetime.now().isoformat()
                }
            }
            self.save()
            
    def save(self):
        """Сохранение пользователей"""
        with open(self.filename, 'w', encoding='utf-8') as f:
            json.dump(self.users, f, indent=4, ensure_ascii=False)
            
    def authenticate(self, username, password):
        """Проверка учетных данных"""
        if username in self.users:
            return self.users[username]["password"] == password
        return False
        
    def add_user(self, username, password):
        """Добавление нового пользователя"""
        if username not in self.users:
            self.users[username] = {
                "password": password,
                "persona_id": 1000 + len(self.users) + 1,
                "created": datetime.now().isoformat()
            }
            self.save()
            return True
        return False

class ServerStorage:
    """Хранение игровых серверов"""
    
    def __init__(self, filename="servers.json"):
        self.filename = filename
        self.servers = {}
        self.load()
        
    def load(self):
        if os.path.exists(self.filename):
            with open(self.filename, 'r', encoding='utf-8') as f:
                self.servers = json.load(f)
                
    def save(self):
        with open(self.filename, 'w', encoding='utf-8') as f:
            json.dump(self.servers, f, indent=4, ensure_ascii=False)
            
    def add_server(self, server_info):
        """Добавление сервера"""
        server_id = str(len(self.servers) + 1)
        self.servers[server_id] = server_info
        self.save()
        return server_id
        
    def update_server(self, server_id, updates):
        """Обновление информации о сервере"""
        if server_id in self.servers:
            self.servers[server_id].update(updates)
            self.save()
            return True
        return False