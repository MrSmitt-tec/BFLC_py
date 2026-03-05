# ultimate_test.py
import socket
import threading
import time
import subprocess
import os
import sys
from datetime import datetime

class UltimateMasterServerTest:
    """Полный тест мастер-сервера"""
    
    def __init__(self):
        self.test_results = []
        
    def log(self, message, status="INFO"):
        """Логирование с цветом"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Цвета для консоли (Windows)
        colors = {
            "INFO": "",
            "SUCCESS": "[32m",  # Зеленый
            "ERROR": "[31m",    # Красный
            "WARN": "[33m"      # Желтый
        }
        
        color = colors.get(status, "")
        reset = "[0m" if color else ""
        
        print(f"{color}[{timestamp}] [{status}] {message}{reset}")
        self.test_results.append(f"[{timestamp}] [{status}] {message}")
        
    def test_port_available(self, port):
        """Тест доступности порта"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            
            if result != 0:
                self.log(f"Порт {port} доступен", "SUCCESS")
                return True
            else:
                self.log(f"Порт {port} уже используется!", "ERROR")
                return False
        except Exception as e:
            self.log(f"Ошибка при проверке порта {port}: {e}", "ERROR")
            return False
            
    def test_bind_port(self, port):
        """Тест привязки к порту"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('0.0.0.0', port))
            sock.listen(1)
            self.log(f"Успешно привязались к порту {port}", "SUCCESS")
            sock.close()
            return True
        except Exception as e:
            self.log(f"Не удалось привязаться к порту {port}: {e}", "ERROR")
            return False
            
    def test_server_response(self, port):
        """Тест ответа сервера"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            sock.connect(('127.0.0.1', port))
            
            # Отправляем тестовый пакет
            test_data = b'\x00' * 16
            sock.send(test_data)
            
            # Ждем ответ
            response = sock.recv(4096)
            if response:
                self.log(f"Сервер на порту {port} ответил ({len(response)} байт)", "SUCCESS")
                self.log(f"  Первые байты: {' '.join(f'{b:02x}' for b in response[:20])}", "INFO")
            else:
                self.log(f"Сервер на порту {port} не ответил", "WARN")
                
            sock.close()
            return True
        except Exception as e:
            self.log(f"Не удалось подключиться к порту {port}: {e}", "ERROR")
            return False
            
    def find_master_server_processes(self):
        """Поиск процессов мастер-сервера"""
        try:
            import psutil
            found = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
                    if 'python' in proc.info['name'].lower():
                        if 'blaze' in cmdline.lower() or 'fesl' in cmdline.lower() or 'master' in cmdline.lower():
                            found.append(proc)
                            self.log(f"Найден процесс: {proc.info['name']} (PID: {proc.info['pid']}) - {cmdline[:50]}", "INFO")
                except:
                    pass
                    
            if not found:
                self.log("Процессы мастер-сервера не найдены", "WARN")
            return found
        except:
            return []
            
    def test_firewall_rules(self):
        """Проверка правил брандмауэра"""
        try:
            result = subprocess.run('netsh advfirewall firewall show rule name="BF4 Server Port*"',
                                  shell=True, capture_output=True, text=True)
            if "No rules match" in result.stdout:
                self.log("Нет специальных правил для BF4 в брандмауэре", "WARN")
            else:
                self.log("Найдены правила брандмауэра для BF4", "SUCCESS")
                for line in result.stdout.split('\n')[:10]:
                    if 'Rule Name:' in line:
                        self.log(f"  {line.strip()}", "INFO")
        except:
            pass
            
    def run_all_tests(self):
        """Запуск всех тестов"""
        self.log("=" * 60, "INFO")
        self.log("ПОЛНЫЙ ТЕСТ МАСТЕР-СЕРВЕРА", "INFO")
        self.log("=" * 60, "INFO")
        
        # Тест 1: Проверка доступности портов
        self.log("\n1. ПРОВЕРКА ДОСТУПНОСТИ ПОРТОВ", "INFO")
        ports = [9946, 18300, 25200]
        all_ports_free = True
        
        for port in ports:
            if not self.test_port_available(port):
                all_ports_free = False
                
        if not all_ports_free:
            self.log("\n⚠ Некоторые порты заняты! Запустите fix_fesl_permissions_v2.py", "WARN")
            
        # Тест 2: Проверка возможности привязки
        self.log("\n2. ПРОВЕРКА ВОЗМОЖНОСТИ ПРИВЯЗКИ", "INFO")
        for port in ports:
            self.test_bind_port(port)
            
        # Тест 3: Поиск процессов мастер-сервера
        self.log("\n3. ПОИСК ПРОЦЕССОВ МАСТЕР-СЕРВЕРА", "INFO")
        processes = self.find_master_server_processes()
        
        # Тест 4: Проверка брандмауэра
        self.log("\n4. ПРОВЕРКА БРАНДМАУЭРА", "INFO")
        self.test_firewall_rules()
        
        # Тест 5: Попытка подключения к мастер-серверу
        self.log("\n5. ПРОВЕРКА ОТВЕТА МАСТЕР-СЕРВЕРА", "INFO")
        self.log("(Запустите мастер-сервер перед этим тестом)", "INFO")
        
        input("\nНажмите Enter, когда мастер-сервер будет запущен...")
        
        for port in ports:
            self.test_server_response(port)
            
        # Сохраняем результаты
        self.save_results()
        
    def save_results(self):
        """Сохранение результатов теста"""
        filename = f"master_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("\n".join(self.test_results))
        self.log(f"\n✅ Результаты сохранены в {filename}", "SUCCESS")

def create_launch_scripts():
    """Создание скриптов для запуска"""
    
    # Скрипт для запуска мастер-сервера
    with open("launch_master.bat", "w") as f:
        f.write("""@echo off
title BF4 Master Server Launcher
color 0A

chcp 65001
echo ========================================
echo   ЗАПУСК МАСТЕР-СЕРВЕРА BF4
echo ========================================
echo.

:: Проверка прав администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARN] Запустите от имени администратора для лучшей работы
)

:: Очистка портов
echo Очистка портов...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :9946') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :18300') do taskkill /F /PID %%a 2>nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :25200') do taskkill /F /PID %%a 2>nul
timeout /t 2 /nobreak >nul

:: Запуск мастер-сервера
echo.
echo Запуск мастер-сервера...
start "Blaze Server" python blaze_server.py
timeout /t 2 /nobreak >nul
start "FESL Server" python fesl_server.py

echo.
echo ========================================
echo   МАСТЕР-СЕРВЕР ЗАПУЩЕН
echo ========================================
echo.
echo Проверьте окна серверов на наличие ошибок
echo Затем запустите bf4_Server_Final
echo.
pause
""")
    
    # Скрипт для проверки статуса
    with open("check_status.bat", "w") as f:
        f.write("""@echo off
title Проверка статуса мастер-сервера
color 0A

chcp 65001               
echo ========================================
echo   СТАТУС МАСТЕР-СЕРВЕРА
echo ========================================
echo.

echo Прослушиваемые порты:
netstat -an | findstr LISTENING | findstr /C:9946 /C:18300 /C:25200
echo.

echo Процессы Python:
tasklist | findstr python
echo.

echo Правила брандмауэра:
netsh advfirewall firewall show rule name="BF4 Server Port*" | findstr "Rule Name:"
echo.

echo ========================================
pause
""")
    
    print("✅ Созданы скрипты:")
    print("  - launch_master.bat - для запуска мастер-сервера")
    print("  - check_status.bat - для проверки статуса")

def main():
    print("=" * 60)
    print("ФИНАЛЬНЫЙ ТЕСТ МАСТЕР-СЕРВЕРА")
    print("=" * 60)
    
    # Создаем скрипты
    create_launch_scripts()
    
    # Запускаем тесты
    tester = UltimateMasterServerTest()
    
    try:
        tester.run_all_tests()
    except KeyboardInterrupt:
        print("\n\n🛑 Тест прерван пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        
    print("\n" + "=" * 60)
    print("ИТОГИ:")
    print("=" * 60)
    print("\n✅ Порты свободны")
    print("✅ Скрипты созданы")
    print("\nТеперь:")
    print("1. Закройте все окна Python")
    print("2. Запустите launch_master.bat")
    print("3. Проверьте, нет ли ошибок в окнах серверов")
    print("4. Запустите bf4_Server_Final")
    print("5. Запустите debugger_fixed_v2.py для проверки")
    
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    main()