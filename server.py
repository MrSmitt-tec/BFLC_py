# server.py
import socket
import select
import threading
import struct
from collections import defaultdict

from handlers.authentication import AuthenticationHandler
from handlers.gamemanager import GameManagerHandler
from utils.logger import get_logger

class BlazeServer:
    """Основной сервер Blaze"""
    
    # Компоненты Blaze
    COMPONENTS = {
        0x01: "Authentication",
        0x02: "GameManager",
        0x03: "Stats",
        0x04: "Util"
    }
    
    def __init__(self, host="0.0.0.0", port=9946, gui=None):
        self.host = host
        self.port = port
        self.gui = gui
        self.logger = get_logger('BlazeServer')
        
        # Сокет сервера
        self.server_socket = None
        self.running = False
        
        # Активные клиентские соединения
        self.clients = {}
        self.client_sockets = []
        
        # Игровые серверы
        self.game_servers = {}
        
        # Обработчики команд
        self.handlers = {
            'Authentication': AuthenticationHandler(self),
            'GameManager': GameManagerHandler(self)
        }
        
    def start(self):
        """Запуск сервера"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.server_socket.setblocking(False)
            
            self.running = True
            
            # Основной цикл
            self.log(f"Сервер запущен на {self.host}:{self.port}")
            
            while self.running:
                try:
                    # Проверяем новые соединения
                    readable, _, _ = select.select([self.server_socket] + self.client_sockets, [], [], 0.1)
                    
                    for sock in readable:
                        if sock is self.server_socket:
                            # Новое соединение
                            client_sock, addr = self.server_socket.accept()
                            client_sock.setblocking(False)
                            self.client_sockets.append(client_sock)
                            self.clients[client_sock] = {
                                'address': addr,
                                'buffer': b'',
                                'authenticated': False,
                                'persona_id': None
                            }
                            self.log(f"Новое соединение от {addr[0]}:{addr[1]}")
                        else:
                            # Данные от клиента
                            try:
                                data = sock.recv(4096)
                                if data:
                                    self.handle_client_data(sock, data)
                                else:
                                    # Клиент отключился
                                    self.disconnect_client(sock)
                            except Exception as e:
                                self.log(f"Ошибка при чтении данных: {e}")
                                self.disconnect_client(sock)
                                
                except Exception as e:
                    if self.running:  # Игнорируем ошибки при остановке
                        self.log(f"Ошибка в основном цикле: {e}")
                        
        except Exception as e:
            self.log(f"Критическая ошибка сервера: {e}")
            self.running = False
            
    def handle_client_data(self, client_sock, data):
        """Обработка данных от клиента"""
        client = self.clients.get(client_sock)
        if not client:
            return
            
        client['buffer'] += data
        
        # Пытаемся разобрать пакеты из буфера
        while len(client['buffer']) >= 16:  # Минимальный размер заголовка
            # Читаем заголовок
            header = client['buffer'][:16]
            component, command, msg_id, error_code, msg_type = struct.unpack('<HBBIB', header[:9])
            
            # Получаем длину тела из оставшихся байт заголовка
            body_length = struct.unpack('<I', header[12:16])[0]
            
            total_length = 16 + body_length
            
            if len(client['buffer']) >= total_length:
                # Полный пакет получен
                packet_data = client['buffer'][16:total_length]
                client['buffer'] = client['buffer'][total_length:]
                
                # Обрабатываем пакет
                self.process_packet(client_sock, component, command, msg_id, packet_data)
            else:
                # Ждем остальные данные
                break
                
    def process_packet(self, client_sock, component, command, msg_id, data):
        """Обработка одного пакета"""
        component_name = self.COMPONENTS.get(component, f"Unknown(0x{component:02X})")
        
        self.log(f"Получен пакет: компонент={component_name}(0x{component:02X}), "
                f"команда=0x{command:02X}, msg_id={msg_id}")
        
        # Находим обработчик
        handler = self.handlers.get(component_name)
        if handler:
            try:
                response = handler.handle_command(command, data, client_sock)
                if response:
                    self.send_packet(client_sock, component, command, msg_id, response, 0)
            except Exception as e:
                self.log(f"Ошибка в обработчике {component_name}: {e}")
                # Отправляем ошибку
                self.send_packet(client_sock, component, command, msg_id, b'', 0xFFFF)
        else:
            self.log(f"Нет обработчика для компонента {component_name}")
            # Отправляем заглушку
            self.send_packet(client_sock, component, command, msg_id, b'\x00', 0)
            
    def send_packet(self, client_sock, component, command, msg_id, data, error_code=0):
        """Отправка пакета клиенту"""
        # Формируем заголовок
        header = struct.pack('<HBBIBI', component, command, msg_id, error_code, 0, len(data))
        
        # Отправляем
        try:
            client_sock.send(header + data)
            self.log(f"Отправлен ответ: компонент=0x{component:02X}, команда=0x{command:02X}")
        except Exception as e:
            self.log(f"Ошибка при отправке: {e}")
            
    def disconnect_client(self, client_sock):
        """Отключение клиента"""
        if client_sock in self.clients:
            addr = self.clients[client_sock]['address']
            self.log(f"Клиент {addr[0]}:{addr[1]} отключился")
            del self.clients[client_sock]
            
        if client_sock in self.client_sockets:
            self.client_sockets.remove(client_sock)
            
        try:
            client_sock.close()
        except:
            pass
            
    def stop(self):
        """Остановка сервера"""
        self.running = False
        self.log("Остановка сервера...")
        
        # Закрываем все соединения
        for client_sock in self.client_sockets[:]:
            self.disconnect_client(client_sock)
            
        if self.server_socket:
            self.server_socket.close()
            
        self.log("Сервер остановлен")
        
    def log(self, message):
        """Логирование с передачей в GUI"""
        self.logger.info(message)
        if self.gui:
            self.gui.log(message)