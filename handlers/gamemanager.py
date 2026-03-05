# handlers/gamemanager.py
import json
import os
import struct

class GameManagerHandler:
    """Обработчик команд управления игровыми серверами"""
    
    # Команды GameManager
    COMMANDS = {
        0x01: "register_server",
        0x02: "update_server",
        0x03: "get_server_list",
        0x04: "server_heartbeat"
    }
    
    def __init__(self, server):
        self.server = server
        self.servers_file = "game_servers.json"
        self.load_servers()
        
    def load_servers(self):
        """Загрузка серверов из файла"""
        if os.path.exists(self.servers_file):
            with open(self.servers_file, 'r') as f:
                saved_servers = json.load(f)
                for server_id, server_info in saved_servers.items():
                    self.server.game_servers[server_id] = server_info
                    
    def save_servers(self):
        """Сохранение серверов в файл"""
        with open(self.servers_file, 'w') as f:
            json.dump(self.server.game_servers, f, indent=4)
            
    def handle_command(self, command, data, client_sock):
        """Обработка команд GameManager"""
        command_name = self.COMMANDS.get(command, f"unknown(0x{command:02X})")
        self.server.log(f"GameManagerHandler: обработка команды {command_name}")
        
        if command == 0x01:  # register_server
            return self.handle_register_server(data, client_sock)
        elif command == 0x02:  # update_server
            return self.handle_update_server(data, client_sock)
        elif command == 0x03:  # get_server_list
            return self.handle_get_server_list(data, client_sock)
        elif command == 0x04:  # server_heartbeat
            return self.handle_server_heartbeat(data, client_sock)
        else:
            self.server.log(f"Неизвестная команда GameManager: 0x{command:02X}")
            return None
            
    def handle_register_server(self, data, client_sock):
        """Регистрация нового игрового сервера"""
        try:
            # Упрощенный парсинг данных сервера
            # В реальности нужно разбирать TDF структуру
            server_id = len(self.server.game_servers) + 1000
            
            # Пример данных сервера
            server_info = {
                'id': server_id,
                'name': f"BF4 Server #{server_id}",
                'ip': self.server.clients[client_sock]['address'][0],
                'port': 25200,  # Стандартный порт BF4
                'current_players': 0,
                'max_players': 32,
                'map': "Operation Locker",
                'gamemode': "Conquest",
                'passworded': False,
                'ranked': True,
                'punkbuster': True,
                'fairfight': True,
                'registered': True
            }
            
            self.server.game_servers[str(server_id)] = server_info
            self.save_servers()
            
            self.server.log(f"Зарегистрирован новый сервер: {server_info['name']} (ID: {server_id})")
            
            # Возвращаем ID сервера
            return struct.pack('<I', server_id)
            
        except Exception as e:
            self.server.log(f"Ошибка при регистрации сервера: {e}")
            return None
            
    def handle_update_server(self, data, client_sock):
        """Обновление информации о сервере"""
        try:
            # В реальности нужно разобрать обновленные данные
            self.server.log("Получено обновление сервера")
            
            # Обновляем в GUI
            if self.server.gui:
                self.server.gui.refresh_servers_list()
                
            return b'\x01'  # Успех
            
        except Exception as e:
            self.server.log(f"Ошибка при обновлении сервера: {e}")
            return None
            
    def handle_get_server_list(self, data, client_sock):
        """Отправка списка серверов клиенту"""
        try:
            self.server.log(f"Запрос списка серверов. Всего серверов: {len(self.server.game_servers)}")
            
            # Формируем список серверов в формате, понятном клиенту
            # Это упрощенная версия, в реальности нужен правильный TDF формат
            
            server_list = []
            for server_id, server_info in self.server.game_servers.items():
                # Простая структура: ID сервера + основная информация
                server_data = {
                    'id': int(server_id),
                    'name': server_info['name'],
                    'ip': server_info['ip'],
                    'port': server_info['port'],
                    'players': server_info['current_players'],
                    'max_players': server_info['max_players'],
                    'map': server_info['map'],
                    'mode': server_info['gamemode']
                }
                server_list.append(server_data)
                
            # Здесь должна быть сериализация в TDF
            # Для примера возвращаем JSON
            return json.dumps(server_list).encode()
            
        except Exception as e:
            self.server.log(f"Ошибка при формировании списка серверов: {e}")
            return b'\x00'
            
    def handle_server_heartbeat(self, data, client_sock):
        """Обработка heartbeat от сервера"""
        self.server.log("Получен heartbeat от игрового сервера")
        return b'\x01'  # Подтверждение