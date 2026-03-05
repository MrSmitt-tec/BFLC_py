# handlers/authentication.py (обновленная версия)
import json
import hashlib
import os
import datetime
from utils.tdf_encoder import TDFDecoder, TDFEncoder, TDFType

class AuthenticationHandler:
    """Обработчик команд аутентификации с поддержкой TDF"""
    
    # Команды аутентификации (из Blaze SDK)
    COMMANDS = {
        0x01: "login",
        0x02: "logout",
        0x03: "create_account",
        0x04: "get_persona",
        0x05: "get_profile",
        0x06: "update_profile",
        0x0A: "nuget_login",  # Nintendo User Account login
        0x0B: "playstation_login",
        0x0C: "xbox_login"
    }
    
    # Теги для полей в TDF
    TAGS = {
        'USERNAME': 0x01,
        'PASSWORD': 0x02,
        'EMAIL': 0x03,
        'PERSONA_ID': 0x04,
        'SESSION_KEY': 0x05,
        'ERROR_CODE': 0x06,
        'ERROR_MSG': 0x07,
        'ACCOUNT_STATUS': 0x08,
        'LAST_LOGIN': 0x09,
        'COUNTRY': 0x0A,
        'LANGUAGE': 0x0B,
        'BIRTHDAY': 0x0C,
        'PROFILE_ID': 0x0D,
        'GAME_TOKEN': 0x0E
    }
    
    def __init__(self, server):
        self.server = server
        self.users_file = "users.json"
        self.sessions = {}  # session_key -> user_data
        self.load_users()
        
    def load_users(self):
        """Загрузка пользователей из файла"""
        if os.path.exists(self.users_file):
            with open(self.users_file, 'r', encoding='utf-8') as f:
                self.users = json.load(f)
        else:
            # Создаем тестовых пользователей с правильной структурой
            self.users = {
                "testuser": {
                    "password": self.hash_password("test123"),
                    "persona_id": 1001,
                    "profile_id": 2001,
                    "email": "test@example.com",
                    "country": "RU",
                    "language": "ru",
                    "created": datetime.datetime.now().isoformat(),
                    "last_login": None
                },
                "admin": {
                    "password": self.hash_password("admin"),
                    "persona_id": 1000,
                    "profile_id": 2000,
                    "email": "admin@localhost",
                    "country": "US",
                    "language": "en",
                    "created": datetime.datetime.now().isoformat(),
                    "last_login": None
                }
            }
            self.save_users()
            
    def save_users(self):
        """Сохранение пользователей в файл"""
        with open(self.users_file, 'w', encoding='utf-8') as f:
            json.dump(self.users, f, indent=4, ensure_ascii=False)
            
    def hash_password(self, password):
        """Хеширование пароля"""
        return hashlib.sha256(password.encode()).hexdigest()
        
    def handle_command(self, command, data, client_sock):
        """Обработка команд аутентификации с TDF парсингом"""
        command_name = self.COMMANDS.get(command, f"unknown(0x{command:02X})")
        self.server.log(f"AuthenticationHandler: обработка команды {command_name}")
        
        # Декодируем TDF данные
        decoder = TDFDecoder(data)
        decoded_data = decoder.decode()
        self.server.log(f"Декодированные данные: {decoded_data}")
        
        if command == 0x01:  # login
            return self.handle_login(decoded_data, client_sock)
        elif command == 0x02:  # logout
            return self.handle_logout(decoded_data, client_sock)
        elif command == 0x03:  # create_account
            return self.handle_create_account(decoded_data, client_sock)
        elif command == 0x04:  # get_persona
            return self.handle_get_persona(decoded_data, client_sock)
        elif command == 0x05:  # get_profile
            return self.handle_get_profile(decoded_data, client_sock)
        elif command == 0x0B:  # playstation_login (часто используется)
            return self.handle_console_login(decoded_data, client_sock)
        else:
            self.server.log(f"Неизвестная команда аутентификации: 0x{command:02X}")
            return self.create_error_response("Unknown command")
            
    def handle_login(self, decoded_data, client_sock):
        """Обработка логина с TDF форматом"""
        try:
            # Извлекаем данные из TDF
            username = None
            password = None
            
            for tag_data in decoded_data.values():
                tag = tag_data['tag']
                if tag == self.TAGS['USERNAME']:
                    username = tag_data['value']
                elif tag == self.TAGS['PASSWORD']:
                    password = tag_data['value']
                    
            if not username or not password:
                return self.create_error_response("Missing credentials")
                
            self.server.log(f"Попытка входа: {username}")
            
            # Проверяем пользователя
            if username in self.users:
                stored_hash = self.users[username]["password"]
                if stored_hash == self.hash_password(password):
                    # Успешный вход
                    session_key = hashlib.md5(f"{username}{datetime.datetime.now()}".encode()).hexdigest()
                    
                    # Сохраняем сессию
                    self.sessions[session_key] = {
                        'username': username,
                        'persona_id': self.users[username]["persona_id"],
                        'profile_id': self.users[username]["profile_id"],
                        'login_time': datetime.datetime.now().isoformat()
                    }
                    
                    # Обновляем время последнего входа
                    self.users[username]["last_login"] = datetime.datetime.now().isoformat()
                    self.save_users()
                    
                    # Обновляем клиент
                    client = self.server.clients.get(client_sock)
                    if client:
                        client['authenticated'] = True
                        client['persona_id'] = self.users[username]["persona_id"]
                        client['session_key'] = session_key
                        
                    self.server.log(f"Пользователь {username} успешно вошел")
                    
                    # Формируем ответ в TDF формате
                    encoder = TDFEncoder()
                    response_fields = {
                        self.TAGS['PERSONA_ID']: self.users[username]["persona_id"],
                        self.TAGS['SESSION_KEY']: session_key,
                        self.TAGS['ACCOUNT_STATUS']: 1,  # Active
                        self.TAGS['LAST_LOGIN']: datetime.datetime.now()
                    }
                    
                    return encoder.encode_struct(response_fields)
                    
            self.server.log(f"Неудачная попытка входа для {username}")
            return self.create_error_response("Invalid credentials")
            
        except Exception as e:
            self.server.log(f"Ошибка при логине: {e}")
            return self.create_error_response(f"Login error: {e}")
            
    def handle_console_login(self, decoded_data, client_sock):
        """Обработка логина с консоли (PSN/XBL)"""
        # Для консолей часто используется упрощенная аутентификация
        self.server.log("Консольный логин (PSN/XBL)")
        
        # Создаем автоматическую сессию для консольных пользователей
        session_key = hashlib.md5(f"console{datetime.datetime.now()}".encode()).hexdigest()
        
        encoder = TDFEncoder()
        response_fields = {
            self.TAGS['PERSONA_ID']: 2000,  # Стандартный ID для консолей
            self.TAGS['SESSION_KEY']: session_key,
            self.TAGS['GAME_TOKEN']: "CONSOLE_TOKEN_12345"
        }
        
        return encoder.encode_struct(response_fields)
        
    def handle_get_persona(self, decoded_data, client_sock):
        """Получение информации о персонаже"""
        client = self.server.clients.get(client_sock)
        if client and client.get('authenticated'):
            persona_id = client.get('persona_id', 1001)
            
            encoder = TDFEncoder()
            response_fields = {
                self.TAGS['PERSONA_ID']: persona_id,
                0x10: "TestPersona",  # Имя персонажа
                0x11: 1,  # Уровень
                0x12: 1000,  # Опыт
                0x13: 50  # Ранг
            }
            
            return encoder.encode_struct(response_fields)
        return self.create_error_response("Not authenticated")
        
    def handle_get_profile(self, decoded_data, client_sock):
        """Получение профиля пользователя"""
        client = self.server.clients.get(client_sock)
        if client and client.get('authenticated'):
            username = None
            for u, data in self.users.items():
                if data['persona_id'] == client.get('persona_id'):
                    username = u
                    break
                    
            if username:
                user_data = self.users[username]
                encoder = TDFEncoder()
                response_fields = {
                    self.TAGS['PROFILE_ID']: user_data['profile_id'],
                    self.TAGS['COUNTRY']: user_data['country'],
                    self.TAGS['LANGUAGE']: user_data['language'],
                    self.TAGS['EMAIL']: user_data['email']
                }
                return encoder.encode_struct(response_fields)
                
        return self.create_error_response("Profile not found")
        
    def handle_create_account(self, decoded_data, client_sock):
        """Создание новой учетной записи"""
        try:
            # Извлекаем данные
            username = None
            password = None
            email = None
            
            for tag_data in decoded_data.values():
                tag = tag_data['tag']
                if tag == self.TAGS['USERNAME']:
                    username = tag_data['value']
                elif tag == self.TAGS['PASSWORD']:
                    password = tag_data['value']
                elif tag == self.TAGS['EMAIL']:
                    email = tag_data['value']
                    
            if not username or not password:
                return self.create_error_response("Missing required fields")
                
            if username in self.users:
                return self.create_error_response("Username already exists")
                
            # Создаем нового пользователя
            new_id = 1000 + len(self.users) + 1
            self.users[username] = {
                "password": self.hash_password(password),
                "persona_id": new_id,
                "profile_id": 2000 + len(self.users) + 1,
                "email": email or f"{username}@example.com",
                "country": "RU",
                "language": "ru",
                "created": datetime.datetime.now().isoformat(),
                "last_login": None
            }
            self.save_users()
            
            self.server.log(f"Создан новый пользователь: {username}")
            
            # Возвращаем успех
            encoder = TDFEncoder()
            response_fields = {
                self.TAGS['PERSONA_ID']: new_id,
                self.TAGS['ACCOUNT_STATUS']: 1
            }
            return encoder.encode_struct(response_fields)
            
        except Exception as e:
            self.server.log(f"Ошибка при создании аккаунта: {e}")
            return self.create_error_response(f"Creation error: {e}")
            
    def handle_logout(self, decoded_data, client_sock):
        """Обработка выхода"""
        client = self.server.clients.get(client_sock)
        if client:
            # Удаляем сессию
            if 'session_key' in client:
                self.sessions.pop(client['session_key'], None)
            client['authenticated'] = False
            self.server.log("Пользователь вышел")
            
        encoder = TDFEncoder()
        return encoder.encode_struct({self.TAGS['ACCOUNT_STATUS']: 0})
        
    def create_error_response(self, error_msg):
        """Создание ответа с ошибкой в TDF формате"""
        encoder = TDFEncoder()
        response_fields = {
            self.TAGS['ERROR_CODE']: 1,
            self.TAGS['ERROR_MSG']: error_msg
        }
        return encoder.encode_struct(response_fields)