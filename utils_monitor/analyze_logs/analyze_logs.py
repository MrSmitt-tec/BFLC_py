# analyze_logs.py
import re
import json
from collections import defaultdict
import os

def analyze_log_file(log_file):
    """Анализ файла лога для извлечения всех соединений"""
    
    connections = []
    ea_connections = []
    local_connections = []
    
    print(f"Анализ файла: {log_file}")
    print("=" * 60)
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        for line in lines:
            # Ищем строки с соединениями
            if "->" in line and ":" in line:
                # Извлекаем IP и порты
                match = re.search(r'(\d+\.\d+\.\d+\.\d+):(\d+)\s*->\s*(\d+\.\d+\.\d+\.\d+):(\d+)', line)
                if match:
                    local_ip, local_port, remote_ip, remote_port = match.groups()
                    
                    conn = {
                        'local': f"{local_ip}:{local_port}",
                        'remote': f"{remote_ip}:{remote_port}",
                        'remote_ip': remote_ip,
                        'remote_port': int(remote_port),
                        'local_port': int(local_port),
                        'line': line.strip()
                    }
                    
                    connections.append(conn)
                    
                    # Проверяем, не EA ли это
                    if is_ea_ip(remote_ip):
                        ea_connections.append(conn)
                        print(f"⚠ EA: {conn['remote']}")
                    else:
                        local_connections.append(conn)
                        print(f"📡 Локальное: {conn['remote']}")
                        
        # Анализируем результаты
        print("\n" + "=" * 60)
        print("РЕЗУЛЬТАТЫ АНАЛИЗА")
        print("=" * 60)
        
        print(f"\nВсего соединений: {len(connections)}")
        print(f"К EA: {len(ea_connections)}")
        print(f"Локальных: {len(local_connections)}")
        
        if ea_connections:
            print("\n⚠ ВАЖНО: Процесс пытается подключиться к серверам EA!")
            print("Нужно перенаправить следующие адреса:")
            
            unique_ips = set()
            for conn in ea_connections:
                if conn['remote_ip'] not in unique_ips:
                    unique_ips.add(conn['remote_ip'])
                    print(f"  - {conn['remote_ip']}:{conn['remote_port']}")
                    
        if local_connections:
            print("\n✅ Локальные соединения:")
            for conn in local_connections[:10]:
                print(f"  - {conn['remote']}")
                
        return connections, ea_connections, local_connections
        
    except FileNotFoundError:
        print(f"Файл {log_file} не найден")
        return [], [], []
        
def is_ea_ip(ip):
    """Проверка, принадлежит ли IP EA"""
    ea_ranges = [
        '159.153.', '159.153.64.', '159.153.92.', '159.153.124.',
        '159.153.144.', '159.153.208.', '159.153.240.',
        '204.244.', '208.76.', '208.76.32.', '208.76.33.'
    ]
    return any(ip.startswith(prefix) for prefix in ea_ranges)

def generate_redirect_rules(ea_connections):
    """Генерация правил для редиректора"""
    
    rules = {
        'hosts_entries': [],
        'portproxy_rules': [],
        'firewall_rules': []
    }
    
    if not ea_connections:
        print("\nНет соединений с EA для перенаправления")
        return rules
        
    # Группируем по портам
    port_groups = defaultdict(set)
    for conn in ea_connections:
        port_groups[conn['remote_port']].add(conn['remote_ip'])
        
    print("\n" + "=" * 60)
    print("ПРАВИЛА ДЛЯ ПЕРЕНАПРАВЛЕНИЯ")
    print("=" * 60)
    
    # 1. Правила для hosts файла
    print("\n1. ДЛЯ ФАЙЛА HOSTS (C:\\Windows\\System32\\drivers\\etc\\hosts):")
    print("-" * 40)
    
    # Сопоставляем порты с известными сервисами
    service_map = {
        9946: ['blaze.battlefield.com', 'blaze-dlc.ea.com'],
        18300: ['fesl.battlefield.com', 'bf4.fesl.ea.com'],
        17480: ['gosredirector.ea.com'],
        42100: ['voice.battlefield.com']
    }
    
    for port, ips in port_groups.items():
        domains = service_map.get(port, [f"unknown{port}.ea.com"])
        for domain in domains:
            rule = f"127.0.0.1 {domain}"
            print(rule)
            rules['hosts_entries'].append(rule)
            
    # 2. Правила для portproxy
    print("\n2. ДЛЯ NETSH PORTPROXY (запустить от администратора):")
    print("-" * 40)
    
    for port in port_groups:
        rule = f'netsh interface portproxy add v4tov4 listenport={port} listenaddress=0.0.0.0 connectport={port} connectaddress=127.0.0.1'
        print(rule)
        rules['portproxy_rules'].append(rule)
        
    # 3. Дополнительные IP для перенаправления
    print("\n3. ДОПОЛНИТЕЛЬНЫЕ IP ДЛЯ ПЕРЕХВАТА:")
    print("-" * 40)
    
    all_ips = set()
    for ips in port_groups.values():
        all_ips.update(ips)
        
    for ip in all_ips:
        print(f"IP: {ip}")
        rules['firewall_rules'].append(ip)
        
    return rules

def save_rules(rules, filename='redirect_rules.json'):
    """Сохранение правил в файл"""
    with open(filename, 'w') as f:
        json.dump(rules, f, indent=4)
    print(f"\n✅ Правила сохранены в {filename}")

def create_redirect_bat(rules, filename='apply_redirect.bat'):
    """Создание bat файла для применения правил"""
    
    bat_content = """@echo off
title BF4 Redirect Rules
color 0A

echo ========================================
echo   Применение правил перенаправления
echo ========================================
echo.

:: Проверка прав администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Запустите от имени администратора!
    pause
    exit /b 1
)

"""
    # Добавляем правила portproxy
    bat_content += """
:: Очистка старых правил
echo Очистка старых правил...
netsh interface portproxy reset
echo.

:: Добавление новых правил
echo Добавление правил перенаправления:
"""
    
    for rule in rules['portproxy_rules']:
        bat_content += f"\n{rule}\n"
        
    bat_content += """
:: Проверка правил
echo.
echo Текущие правила portproxy:
netsh interface portproxy show all

:: Добавление записей в hosts (опционально)
echo.
set /p ADD_HOSTS="Добавить записи в hosts файл? (y/n): "
if /i "%ADD_HOSTS%"=="y" (
    echo Добавление записей в hosts...
    
    set HOSTS_FILE=%SystemRoot%\\System32\\drivers\\etc\\hosts
    
"""
    # Добавляем записи для hosts
    for entry in rules['hosts_entries']:
        bat_content += f'    echo {entry} >> %HOSTS_FILE%\n'
        
    bat_content += """
    echo [OK] Записи добавлены
)

:: Очистка DNS кеша
echo.
echo Очистка DNS кеша...
ipconfig /flushdns

echo.
echo ========================================
echo   Правила успешно применены!
echo ========================================
pause
"""
    
    with open(filename, 'w') as f:
        f.write(bat_content)
    print(f"\n✅ BAT файл создан: {filename}")

def main():
    # Ищем последний файл лога
    log_files = [f for f in os.listdir('.') if f.endswith('.log') or 'debug' in f.lower()]
    
    if not log_files:
        print("Не найдено файлов логов. Укажите путь к файлу лога:")
        log_file = input("> ").strip()
    else:
        print("Найденные файлы логов:")
        for i, f in enumerate(log_files):
            print(f"{i+1}. {f}")
        choice = input("\nВыберите номер файла (Enter для первого): ").strip()
        
        if choice.isdigit() and 1 <= int(choice) <= len(log_files):
            log_file = log_files[int(choice)-1]
        else:
            log_file = log_files[0]
            
    # Анализируем лог
    connections, ea_connections, local_connections = analyze_log_file(log_file)
    
    if ea_connections:
        # Генерируем правила
        rules = generate_redirect_rules(ea_connections)
        
        # Сохраняем правила
        save_rules(rules)
        create_redirect_bat(rules)
        
        print("\n" + "=" * 60)
        print("ДАЛЬНЕЙШИЕ ДЕЙСТВИЯ:")
        print("=" * 60)
        print("1. Запустите apply_redirect.bat от имени администратора")
        print("2. Перезапустите bf4_Server_Final")
        print("3. Проверьте логи снова")
        
    else:
        print("\n❌ Не найдено подключений к EA серверам!")
        print("Это может означать, что:")
        print("1. Процесс уже использует локальные адреса")
        print("2. Процесс не пытается подключиться к мастер-серверу")
        print("3. Нужно проверить конфигурацию сервера")
        
        if local_connections:
            print("\n✅ Обнаружены локальные соединения:")
            for conn in local_connections[:5]:
                print(f"  {conn['remote']}")
                
        # Создаем базовые правила
        print("\nСоздание базовых правил для перенаправления...")
        basic_rules = {
            'hosts_entries': [
                '127.0.0.1 blaze.battlefield.com',
                '127.0.0.1 fesl.battlefield.com',
                '127.0.0.1 bf4master.ea.com',
                '127.0.0.1 gosredirector.ea.com'
            ],
            'portproxy_rules': [
                'netsh interface portproxy add v4tov4 listenport=9946 listenaddress=0.0.0.0 connectport=9946 connectaddress=127.0.0.1',
                'netsh interface portproxy add v4tov4 listenport=18300 listenaddress=0.0.0.0 connectport=18300 connectaddress=127.0.0.1',
                'netsh interface portproxy add v4tov4 listenport=17480 listenaddress=0.0.0.0 connectport=17480 connectaddress=127.0.0.1'
            ],
            'firewall_rules': []
        }
        create_redirect_bat(basic_rules, 'basic_redirect.bat')
        print("Создан базовый файл basic_redirect.bat")

if __name__ == "__main__":
    main()