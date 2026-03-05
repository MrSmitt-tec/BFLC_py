# blaze_server.py
import socket
import threading
import json
import os
import time
from datetime import datetime

class BlazeServer:
    """Blaze сервер для Battlefield 4"""
    
    def __init__(self, host="0.0.0.0", port=9946):
        self.host = host
        self.port = port
        self.running = False
        self.socket = None
        self.clients = {}
        self.game_servers = {}
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[Blaze][{timestamp}] {message}")
        
    def start(self):
        """Запуск сервера"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.listen(5)
            self.socket.settimeout(1)
            
            self.running = True
            self.log(f"✅ Blaze сервер запущен на {self.host}:{self.port}")
            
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
        """Обработка клиента"""
        try:
            # Простой протокол - читаем данные
            data = client_sock.recv(4096)
            if data:
                self.log(f"📦 Получено {len(data)} байт от {addr[0]}:{addr[1]}")
                self.log(f"   Hex: {' '.join(f'{b:02x}' for b in data[:32])}")
                
                # Отправляем простой ответ (Blaze-like приветствие)
                response = bytes.fromhex('01000100000000000000000008000000')
                client_sock.send(response)
                self.log(f"✅ Отправлен ответ")
                
        except Exception as e:
            self.log(f"❌ Ошибка обработки клиента: {e}")
        finally:
            client_sock.close()
            
    def stop(self):
        """Остановка сервера"""
        self.running = False
        if self.socket:
            self.socket.close()
        self.log("🛑 Blaze сервер остановлен")

if __name__ == "__main__":
    server = BlazeServer()
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()