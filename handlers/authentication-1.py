# handlers/authentication.py
import json
import hashlib
import os
from datetime import datetime

class AuthenticationHandler:
    """Обработчик команд аутентификации"""
    
    # Команды аутентификации
    COMMANDS = {
        0x01: "login",
        0x02: "logout",
        0x03: "create_account",
        0x04: "get_persona"
    }
    
    def __init__(self, server):
        self.server = server
        self.users_file = "users.json"
        self.load_users()
        
    def load_users(self):
        """Загрузка пользователей из файла"""
        if os.path.exists(self.users_file):
            with open(self.users_file, 'r') as f:
                self.users = json.load(f)
        else:
            # Создаем тестовых пользователей
            self.users = {
                "testuser": {
                    "password": self.hash_password("test123"),
                    "persona_id": 1001,
                    "email": "test@example.com",
                    "created": datetime.now().isoformat()
                },
                "admin": {
                    "password": self.hash_password("admin"),
                    "persona_id": 1000,
                    "email": "admin@localhost",
                    "created": datetime.now().isoformat()
                }
            }
            self.save_users()
            
    def save_users(self):
        """Сохранение пользователей в файл"""
        with open(self.users_file, 'w') as f:
            json.dump(self.users, f, indent=4)
            
    def hash_password(self, password):
        """Хеширование пароля"""
        return hashlib.sha256(password.encode()).hexdigest()
        
    def handle_command(self, command, data, client_sock):
        """Обработка команд аутентификации"""
        command_name = self.COMMANDS.get(command, f"unknown(0x{command:02X})")
        self.server.log(f"AuthenticationHandler: обработка команды {command_name}")
        
        if command == 0x01:  # login
            return self.handle_login(data, client_sock)
        elif command == 0x02:  # logout
            return self.handle_logout(data, client_sock)
        elif command == 0x03:  # create_account
            return self.handle_create_account(data, client_sock)
        elif command == 0x04:  # get_persona
            return self.handle_get_persona(data, client_sock)
        else:
            self.server.log(f"Неизвестная команда аутентификации: 0x{command:02X}")
            return None
            
    def handle_login(self, data, client_sock):
        """Обработка логина"""
        try:
            # Упрощенный парсинг TDF (в реальности нужно разбирать структуру)
            # Для примера предполагаем, что данные содержат логин и пароль
            username = "testuser"  # Здесь должен быть разбор TDF
            password = "test123"
            
            # Проверяем пользователя
            if username in self.users:
                stored_hash = self.users[username]["password"]
                if stored_hash == self.hash_password(password):
                    # Успешный вход
                    client = self.server.clients.get(client_sock)
                    if client:
                        client['authenticated'] = True
                        client['persona_id'] = self.users[username]["persona_id"]
                        
                    self.server.log(f"Пользователь {username} успешно вошел")
                    
                    # Формируем ответ (упрощенно)
                    # В реальности нужно создать правильную TDF структуру
                    response = b'\x01' + str(self.users[username]["persona_id"]).encode()
                    return response
                    
            self.server.log(f"Неудачная попытка входа для {username}")
            return b'\x00'  # Ошибка
            
        except Exception as e:
            self.server.log(f"Ошибка при логине: {e}")
            return None
            
    def handle_create_account(self, data, client_sock):
        """Создание новой учетной записи"""
        # Здесь должна быть логика создания аккаунта
        self.server.log("Запрос на создание аккаунта")
        return b'\x01'  # Успех
        
    def handle_get_persona(self, data, client_sock):
        """Получение информации о персонаже"""
        client = self.server.clients.get(client_sock)
        if client and client.get('authenticated'):
            persona_id = client.get('persona_id', 1001)
            self.server.log(f"Запрос информации о персонаже {persona_id}")
            return str(persona_id).encode()
        return None
        
    def handle_logout(self, data, client_sock):
        """Обработка выхода"""
        client = self.server.clients.get(client_sock)
        if client:
            client['authenticated'] = False
            self.server.log("Пользователь вышел")
        return b'\x01'