# view_logs.py
import os
import glob
from datetime import datetime

def view_logs():
    """Просмотр сохраненных логов"""
    
    log_dir = "bf4_debug_logs"
    
    if not os.path.exists(log_dir):
        print(f"❌ Папка {log_dir} не найдена")
        return
        
    log_files = glob.glob(os.path.join(log_dir, "*.log"))
    
    if not log_files:
        print("❌ Лог файлы не найдены")
        return
        
    print(f"\n📁 Найдено лог файлов: {len(log_files)}")
    print("-" * 60)
    
    # Сортируем по времени создания (новые сверху)
    log_files.sort(key=os.path.getctime, reverse=True)
    
    for i, log_file in enumerate(log_files[:10]):  # Показываем последние 10
        size = os.path.getsize(log_file)
        modified = datetime.fromtimestamp(os.path.getmtime(log_file))
        
        print(f"{i+1}. {os.path.basename(log_file)}")
        print(f"   Размер: {size} байт")
        print(f"   Изменен: {modified.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
    # Спрашиваем, какой лог показать
    choice = input("Введите номер лога для просмотра (Enter - последний): ").strip()
    
    if choice.isdigit() and 1 <= int(choice) <= len(log_files):
        log_file = log_files[int(choice)-1]
    else:
        log_file = log_files[0]
        
    print(f"\n📄 Просмотр: {log_file}")
    print("=" * 60)
    
    # Показываем содержимое
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
        print(content)
        
    print("=" * 60)
    
    # Спрашиваем, сохранить ли анализ
    analyze = input("\nВыполнить анализ лога? (y/n): ").lower()
    if analyze == 'y':
        analyze_log(log_file)
        
def analyze_log(log_file):
    """Анализ лога"""
    print("\n🔍 АНАЛИЗ ЛОГА")
    print("-" * 60)
    
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Ищем соединения
    import re
    
    # Поиск всех IP адресов
    ips = re.findall(r'\d+\.\d+\.\d+\.\d+', content)
    
    # Поиск соединений с внешними серверами
    external = []
    ea_servers = []
    
    for line in content.split('\n'):
        if '->' in line and ':' in line:
            if '🔴 EA SERVER' in line:
                ea_servers.append(line)
            elif any(x in line for x in ['159.153', '204.244', '208.76']):
                ea_servers.append(line)
            elif '192.168.' not in line and '127.0.0.' not in line:
                external.append(line)
                
    print(f"📊 Статистика:")
    print(f"  Всего строк: {len(content.split('\\n'))}")
    print(f"  Найдено IP адресов: {len(set(ips))}")
    print(f"  Соединений с EA: {len(ea_servers)}")
    print(f"  Других внешних соединений: {len(external)}")
    
    if ea_servers:
        print(f"\n⚠️ СОЕДИНЕНИЯ С EA СЕРВЕРАМИ:")
        for line in ea_servers[:10]:
            print(f"  {line}")
            
    if external:
        print(f"\n🌐 ДРУГИЕ ВНЕШНИЕ СОЕДИНЕНИЯ:")
        for line in external[:10]:
            print(f"  {line}")
            
    # Сохраняем анализ
    with open('log_analysis.txt', 'w') as f:
        f.write(f"Анализ лога: {log_file}\n")
        f.write(f"Время анализа: {datetime.now()}\n")
        f.write(f"Соединений с EA: {len(ea_servers)}\n")
        f.write("\n".join(ea_servers))
        
    print(f"\n✅ Анализ сохранен в log_analysis.txt")

if __name__ == "__main__":
    view_logs()