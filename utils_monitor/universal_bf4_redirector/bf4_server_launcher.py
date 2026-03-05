# bf4_server_launcher.py
import subprocess
import os
import time
import signal
import sys

class BF4ServerLauncher:
    """Умный лаунчер для BF4 сервера с автоматическим перенаправлением"""
    
    def __init__(self, server_exe="bf4_Server_Final.exe"):
        self.server_exe = server_exe
        self.process = None
        self.redirector_process = None
        
    def check_server_exists(self):
        """Проверка существования файла сервера"""
        if not os.path.exists(self.server_exe):
            print(f"❌ Файл {self.server_exe} не найден!")
            return False
        return True
        
    def kill_existing_servers(self):
        """Убийство всех запущенных серверов"""
        print("🔄 Остановка старых процессов...")
        subprocess.run(f'taskkill /f /im {self.server_exe} 2>nul', shell=True)
        time.sleep(2)
        
    def launch_with_redirect(self):
        """Запуск сервера с перенаправлением"""
        
        # Сначала запускаем редиректор
        print("🚀 Запуск универсального редиректора...")
        self.redirector_process = subprocess.Popen(
            ['python', 'universal_bf4_redirector.py'],
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        
        time.sleep(3)  # Даем редиректору время на запуск
        
        # Затем запускаем сервер
        print("🚀 Запуск BF4 сервера...")
        self.process = subprocess.Popen([self.server_exe])
        
        print("\n✅ Сервер и редиректор запущены")
        print("📝 Логи редиректора в отдельном окне")
        print("\nНажмите Ctrl+C для остановки всех процессов")
        
        try:
            # Ожидаем завершения сервера
            self.process.wait()
        except KeyboardInterrupt:
            self.cleanup()
            
    def cleanup(self):
        """Очистка процессов"""
        print("\n🛑 Остановка всех процессов...")
        
        if self.process:
            self.process.terminate()
            
        if self.redirector_process:
            self.redirector_process.terminate()
            
        # Дополнительная очистка
        subprocess.run('taskkill /f /im bf4_Server_Final.exe 2>nul', shell=True)
        subprocess.run('taskkill /f /im python.exe 2>nul', shell=True)
        
        print("✅ Все процессы остановлены")
        
    def run(self):
        """Основной запуск"""
        print("=" * 60)
        print("УМНЫЙ ЛАУНЧЕР BF4 SERVER")
        print("=" * 60)
        
        if not self.check_server_exists():
            return
            
        self.kill_existing_servers()
        self.launch_with_redirect()

if __name__ == "__main__":
    launcher = BF4ServerLauncher()
    
    try:
        launcher.run()
    except KeyboardInterrupt:
        launcher.cleanup()
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        launcher.cleanup()