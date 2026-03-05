# fesl_server.py
import socket
import threading
import json
import os
import time
from datetime import datetime

class FESLServer:
    """FESL сервер для Battlefield 4 (игровые серверы)"""
    
    def __init__(self, host="0.0.0.0", port=18300):
        self.host = host
        self.port = port
        self.running = False
        self.socket = None
        self.game_servers = {}
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[FESL][{timestamp}] {message}")
        
    def start(self):
        """Запуск сервера"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.listen(5)
            self.socket.settimeout(1)
            
            self.running = True
            self.log(f"✅ FESL сервер запущен на {self.host}:{self.port}")
            
            while self.running:
                try:
                    client, addr = self.socket.accept()
                    self.log(f"📡 Подключение от {addr[0]}:{addr[1]}")
                    
                    # Обрабатываем клиента в отдельном потоке
                    thread = threading.Thread(target=self.handle_client, args=(client, addr))
                    thread.daemon = True
                    thread.start()
                    
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self.log(f"❌ Ошибка: {e}")
                        
        except Exception as e:
            self.log(f"❌ Критическая ошибка: {e}")
            
    def handle_client(self, client_sock, addr):
        """Обработка клиента (игрового сервера)"""
        try:
            # Читаем данные
            data = client_sock.recv(4096)
            if data:
                self.log(f"📦 Получено {len(data)} байт от {addr[0]}:{addr[1]}")
                self.log(f"   Hex: {' '.join(f'{b:02x}' for b in data[:32])}")
                
                # Пробуем распарсить как JSON (FESL часто использует JSON)
                try:
                    json_data = json.loads(data.decode('utf-8'))
                    self.log(f"   JSON: {json_data}")
                    
                    # Если это регистрация сервера
                    if 'name' in json_data:
                        server_id = len(self.game_servers) + 1
                        self.game_servers[server_id] = {
                            'id': server_id,
                            'name': json_data.get('name', f'Server {server_id}'),
                            'ip': addr[0],
                            'port': json_data.get('port', 25200),
                            'players': 0,
                            'max_players': json_data.get('max_players', 32)
                        }
                        self.log(f"✅ Зарегистрирован сервер: {json_data.get('name')}")
                        
                        # Отправляем подтверждение
                        response = {'status': 'OK', 'server_id': server_id}
                        client_sock.send(json.dumps(response).encode())
                        
                except:
                    # Если не JSON, отправляем простой ответ
                    response = {'status': 'OK', 'message': 'Connected to FESL'}
                    client_sock.send(json.dumps(response).encode())
                    
        except Exception as e:
            self.log(f"❌ Ошибка обработки клиента: {e}")
        finally:
            client_sock.close()
            
    def stop(self):
        """Остановка сервера"""
        self.running = False
        if self.socket:
            self.socket.close()
        self.log("🛑 FESL сервер остановлен")

if __name__ == "__main__":
    server = FESLServer()
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()