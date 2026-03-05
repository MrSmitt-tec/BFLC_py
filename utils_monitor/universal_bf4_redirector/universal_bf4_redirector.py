# universal_bf4_redirector.py
import socket
import threading
import time
import subprocess
import os
import sys
import ctypes
from datetime import datetime

class UniversalBF4Redirector:
    """Универсальный перехватчик для BF4 Server"""
    
    def __init__(self):
        self.running = False
        self.proxies = []
        self.log_file = f"redirector_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        # Диапазоны IP EA (на основе ваших логов)
        self.ea_ip_ranges = [
            '159.153.',    # Основной диапазон EA
            '159.153.38.', # Ваш первый IP
            '159.153.51.', # Ваш второй IP
            '159.153.64.', 
            '159.153.92.',
            '159.153.124.',
            '204.244.',    # Дополнительный диапазон EA
            '208.76.',     # Дополнительный диапазон EA
            '34.246.',     # AWS (может использоваться EA)
        ]
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_msg + "\n")
            
    def setup_firewall_rules(self):
        """Настройка правил брандмауэра для диапазонов IP"""
        self.log("\n🔧 Настройка брандмауэра...")
        
        # Удаляем старые правила
        subprocess.run('netsh advfirewall firewall delete rule name="BF4 Block EA"', shell=True)
        
        # Создаем правила для каждого диапазона
        for ip_range in self.ea_ip_ranges:
            rule_name = f"BF4 Block EA {ip_range.replace('.', '_')}"
            cmd = f'netsh advfirewall firewall add rule name="{rule_name}" dir=out action=block remoteip={ip_range}0-{ip_range}255'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log(f"  ✅ Заблокирован диапазон {ip_range}0-{ip_range}255")
            else:
                self.log(f"  ❌ Ошибка: {result.stderr}")
                
        # Блокировка конкретных портов (все возможные порты EA)
        ports = [10033, 10221, 44125, 443, 9946, 18300, 17480, 42100, 25200]
        for port in ports:
            cmd = f'netsh advfirewall firewall add rule name="BF4 Block Port {port}" dir=out action=block protocol=TCP remoteport={port}'
            subprocess.run(cmd, shell=True)
            self.log(f"  ✅ Заблокирован порт {port}")
            
    def setup_portproxy(self):
        """Настройка перенаправления всех возможных портов"""
        self.log("\n🔧 Настройка portproxy...")
        
        # Очищаем старые правила
        subprocess.run('netsh interface portproxy reset', shell=True)
        self.log("  ✅ Старые правила очищены")
        
        # Список портов для перенаправления (все, которые могут использоваться)
        ports_to_redirect = [
            10033, 10221, 44125, 443,  # Из ваших логов
            9946, 9947,                 # Blaze
            18300, 18301,               # FESL
            17480, 17481,               # GOS
            42100, 42101,               # Voice
            25200, 25201,               # Game
            4803, 42127,                # Локальные из лога
            8787,                        # Ваш сервер слушает этот порт
            57754, 57963, 61642, 
                        # Динамические порты (диапазон)
            63500, 63501, 63502, 63503, 63504, 63505, 63506, 63507, 63508, 63509,
            63510, 63511, 63512, 63513, 63514, 63515, 63516, 63517, 63518, 63519,
            63520, 63521, 63522, 63523, 63524, 63525, 63526, 63527, 63528, 63529,
            63530, 63531, 63532, 63533, 63534, 63535, 63536, 63537, 63538, 63539,
            63540, 63541, 63542, 63543, 63544, 63545, 63546, 63547, 63548, 63549,
            63550, 63551, 63552, 63553, 63554, 63555, 63556, 63557, 63558, 63559,
            63560, 63561, 63562, 63563, 63564, 63565, 63566, 63567, 63568, 63569,
            63570, 63571, 63572, 63573, 63574, 63575, 63576, 63577, 63578, 63579,
            63580, 63581, 63582, 63583, 63584, 63585, 63586, 63587, 63588, 63589,
            63590, 63591, 63592, 63593, 63594, 63595, 63596, 63597, 63598, 63599   # Динамические порты
        ]
        
        for port in ports_to_redirect:
            cmd = f'netsh interface portproxy add v4tov4 listenport={port} listenaddress=0.0.0.0 connectport={port} connectaddress=127.0.0.1'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log(f"  ✅ Порт {port} -> 127.0.0.1:{port}")
            else:
                # Игнорируем ошибки для портов, которые уже используются
                pass
                
    def setup_hosts(self):
        """Настройка hosts файла"""
        self.log("\n🔧 Настройка hosts файла...")
        
        hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
        
        # Список доменов для перенаправления
        domains = [
            "blaze.battlefield.com",
            "fesl.battlefield.com",
            "bf4master.ea.com",
            "gosredirector.ea.com",
            "gosgvaprod-1.ea.com",
            "battlefield.com",
            "ea.com",
            "dns.ea.com",
            "159.153.38.82",  # Конкретные IP из лога
            "159.153.51.21",
            "34.246.252.113"
        ]
        
        try:
            # Делаем резервную копию
            if os.path.exists(hosts_path):
                backup_path = hosts_path + ".backup"
                if not os.path.exists(backup_path):
                    import shutil
                    shutil.copy2(hosts_path, backup_path)
                    self.log(f"  ✅ Создана резервная копия hosts")
                    
            # Добавляем записи
            with open(hosts_path, 'a') as f:
                f.write("\n# BF4 Universal Redirector\n")
                for domain in domains:
                    f.write(f"127.0.0.1 {domain}\n")
                    
            self.log(f"  ✅ Добавлено {len(domains)} записей в hosts")
            
        except Exception as e:
            self.log(f"  ❌ Ошибка: {e}")
            
    def create_dynamic_proxy(self):
        """Создание динамического прокси для перехвата всех подключений"""
        self.log("\n🔧 Запуск динамического прокси...")
        
        # Запускаем прокси на всех портах, которые могут использоваться
        proxy_threads = []
        
        # Прокси для локальных портов, которые сервер слушает
        local_ports = [8787, 57754, 57963, 61642]
        for port in local_ports:
            proxy = DynamicProxy(port, self)
            proxy.start()
            proxy_threads.append(proxy)
            self.log(f"  ✅ Прокси запущен на порту {port}")
            
        return proxy_threads
        
    def start(self):
        """Запуск всех компонентов"""
        self.log("=" * 60)
        self.log("УНИВЕРСАЛЬНЫЙ ПЕРЕХВАТЧИК BF4 SERVER")
        self.log("=" * 60)
        
        # 1. Настройка брандмауэра
        self.setup_firewall_rules()
        
        # 2. Настройка portproxy
        self.setup_portproxy()
        
        # 3. Настройка hosts
        self.setup_hosts()
        
        # 4. Очистка DNS
        subprocess.run('ipconfig /flushdns', shell=True)
        self.log("\n✅ DNS кеш очищен")
        
        # 5. Запуск динамических прокси
        proxy_threads = self.create_dynamic_proxy()
        
        self.log("\n" + "=" * 60)
        self.log("✅ ВСЕ НАСТРОЙКИ ПРИМЕНЕНЫ")
        self.log("=" * 60)
        self.log("\nТеперь:")
        self.log("1. Перезапустите bf4_Server_Final")
        self.log("2. Запустите debugger_fixed_v2.py для проверки")
        self.log("3. В логе должны появиться 🟢 LOCALHOST соединения")
        self.log(f"\nЛог сохраняется в: {self.log_file}")
        
        try:
            # Держим программу запущенной
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.log("\n\n🛑 Остановка...")
            self.stop()
            
    def stop(self):
        """Остановка"""
        # Удаляем правила брандмауэра
        subprocess.run('netsh advfirewall firewall delete rule name="BF4 Block EA"', shell=True)
        
        # Сбрасываем portproxy
        subprocess.run('netsh interface portproxy reset', shell=True)
        
        self.log("✅ Правила очищены")

class DynamicProxy(threading.Thread):
    """Динамический прокси для перехвата трафика"""
    
    def __init__(self, port, redirector):
        threading.Thread.__init__(self, daemon=True)
        self.port = port
        self.redirector = redirector
        self.running = False
        
    def run(self):
        self.running = True
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('0.0.0.0', self.port))
            sock.listen(5)
            sock.settimeout(1)
            
            while self.running:
                try:
                    client_sock, addr = sock.accept()
                    self.redirector.log(f"  📡 Подключение к порту {self.port} от {addr[0]}")
                    
                    # Просто принимаем и закрываем (для теста)
                    client_sock.close()
                    
                except socket.timeout:
                    continue
                    
        except Exception as e:
            self.redirector.log(f"  ❌ Ошибка на порту {self.port}: {e}")
            
    def stop(self):
        self.running = False

def run_as_admin():
    """Запуск от имени администратора"""
    if ctypes.windll.shell32.IsUserAnAdmin():
        return True
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

if __name__ == "__main__":
    run_as_admin()
    
    redirector = UniversalBF4Redirector()
    redirector.start()