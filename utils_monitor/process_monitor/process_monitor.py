# process_monitor.py
import psutil
import socket
import struct
import threading
import time
import os
import signal
from datetime import datetime
from ctypes import *
from ctypes.wintypes import *

class ProcessTrafficMonitor:
    """Мониторинг и перехват трафика конкретного процесса"""
    
    def __init__(self, process_name="bf4_Server_Final.exe", gui=None):
        self.process_name = process_name
        self.process = None
        self.process_pid = None
        self.running = False
        self.gui = gui
        self.connections = []
        self.captured_packets = []
        
        # Для низкоуровневого перехвата (Windows API)
        self.SetupWindowsAPI()
        
    def SetupWindowsAPI(self):
        """Настройка Windows API для работы с процессами"""
        try:
            self.kernel32 = windll.kernel32
            self.user32 = windll.user32
            self.ws2_32 = windll.ws2_32
            
            # Получаем ID текущего процесса для проверки прав
            self.current_pid = self.kernel32.GetCurrentProcessId()
            
        except Exception as e:
            self.log(f"Ошибка инициализации Windows API: {e}")
            
    def find_process(self):
        """Поиск процесса по имени"""
        for proc in psutil.process_iter(['pid', 'name', 'connections']):
            try:
                if proc.info['name'] and proc.info['name'].lower() == self.process_name.lower():
                    self.process = proc
                    self.process_pid = proc.info['pid']
                    self.log(f"Найден процесс: {proc.info['name']} (PID: {proc.info['pid']})")
                    
                    # Получаем начальные соединения
                    self.update_connections()
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return False
        
    def update_connections(self):
        """Обновление списка соединений процесса"""
        if not self.process:
            return
            
        try:
            # Получаем все соединения процесса
            connections = self.process.connections()
            
            new_connections = []
            for conn in connections:
                conn_info = {
                    'fd': conn.fd,
                    'family': str(conn.family),
                    'type': str(conn.type),
                    'laddr': f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "N/A",
                    'raddr': f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "N/A",
                    'status': conn.status
                }
                new_connections.append(conn_info)
                
                # Логируем новые соединения
                if conn_info not in self.connections:
                    self.log(f"Новое соединение: {conn_info['raddr']} ({conn_info['status']})")
                    
            self.connections = new_connections
            
        except Exception as e:
            self.log(f"Ошибка при получении соединений: {e}")
            
    def start_monitoring(self):
        """Запуск мониторинга процесса"""
        self.running = True
        
        # Сначала ищем процесс
        if not self.find_process():
            self.log(f"Процесс {self.process_name} не найден. Ожидание...")
            
        # Запускаем потоки мониторинга
        self.monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.capture_thread = threading.Thread(target=self.capture_traffic, daemon=True)
        
        self.monitor_thread.start()
        self.capture_thread.start()
        
        self.log(f"Мониторинг процесса {self.process_name} запущен")
        
    def monitor_loop(self):
        """Основной цикл мониторинга"""
        while self.running:
            try:
                # Проверяем, жив ли процесс
                if self.process:
                    try:
                        if not psutil.pid_exists(self.process_pid):
                            self.log("Процесс завершился")
                            self.process = None
                            self.process_pid = None
                    except:
                        self.process = None
                        self.process_pid = None
                        
                # Если процесса нет, ищем снова
                if not self.process:
                    if self.find_process():
                        self.log(f"Процесс {self.process_name} перезапущен")
                        
                # Обновляем соединения
                if self.process:
                    self.update_connections()
                    
                time.sleep(2)  # Проверяем каждые 2 секунды
                
            except Exception as e:
                self.log(f"Ошибка в мониторинге: {e}")
                time.sleep(5)
                
    def capture_traffic(self):
        """Захват трафика процесса с использованием WinDivert"""
        try:
            # Пытаемся импортировать windivert
            try:
                import pydivert
                self.use_pydivert = True
                self.log("Используется pydivert для захвата трафика")
            except ImportError:
                self.use_pydivert = False
                self.log("pydivert не установлен. Используется socket-мониторинг")
                
            if self.use_pydivert:
                self.capture_with_pydivert()
            else:
                self.capture_with_socket()
                
        except Exception as e:
            self.log(f"Ошибка захвата трафика: {e}")
            
    def capture_with_pydivert(self):
        """Захват трафика через WinDivert (требует прав администратора)"""
        import pydivert
        
        # Фильтр для захвата трафика только от нашего процесса
        # К сожалению, WinDivert не фильтрует по процессу напрямую,
        # поэтому будем фильтровать по портам, которые использует процесс
        
        while self.running:
            try:
                if self.process and self.connections:
                    # Собираем все порты, которые использует процесс
                    local_ports = set()
                    remote_ports = set()
                    
                    for conn in self.connections:
                        if conn['laddr'] != "N/A":
                            try:
                                port = int(conn['laddr'].split(':')[1])
                                local_ports.add(port)
                            except:
                                pass
                        if conn['raddr'] != "N/A":
                            try:
                                port = int(conn['raddr'].split(':')[1])
                                remote_ports.add(port)
                            except:
                                pass
                                
                    if local_ports or remote_ports:
                        # Создаем фильтр для захвата
                        filter_str = self.build_filter(local_ports, remote_ports)
                        
                        if filter_str:
                            self.log(f"Захват трафика с фильтром: {filter_str}")
                            
                            with pydivert.WinDivert(filter_str) as w:
                                for packet in w:
                                    if not self.running:
                                        break
                                        
                                    # Проверяем, относится ли пакет к нашему процессу
                                    if self.is_packet_from_process(packet):
                                        self.process_packet(packet)
                                        w.send(packet)  # Отправляем дальше
                                        
            except Exception as e:
                self.log(f"Ошибка в pydivert захвате: {e}")
                time.sleep(5)
                
    def capture_with_socket(self):
        """Захват трафика через raw socket (альтернативный метод)"""
        try:
            # Создаем raw socket для захвата всех пакетов
            # Требует прав администратора
            sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_IP)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
            
            # Включаем promiscuous mode
            if hasattr(socket, 'SO_RCVALL'):
                sock.ioctl(socket.SIO_RCVALL, socket.RCVALL_ON)
                
            self.log("Raw socket захват запущен")
            
            while self.running:
                try:
                    packet, addr = sock.recvfrom(65535)
                    
                    # Анализируем пакет
                    if self.process and self.connections:
                        # Проверяем, относится ли пакет к нашему процессу
                        if self.is_packet_relevant(packet, addr):
                            self.log_packet(packet, addr)
                            
                except socket.timeout:
                    continue
                except Exception as e:
                    self.log(f"Ошибка захвата пакета: {e}")
                    
        except Exception as e:
            self.log(f"Не удалось создать raw socket: {e}")
            self.log("Используется альтернативный метод - мониторинг через psutil")
            
    def build_filter(self, local_ports, remote_ports):
        """Построение фильтра для WinDivert"""
        filters = []
        
        if local_ports:
            port_filter = " or ".join([f"tcp.DstPort == {port}" for port in local_ports])
            filters.append(f"({port_filter})")
            
        if remote_ports:
            port_filter = " or ".join([f"tcp.SrcPort == {port}" for port in remote_ports])
            filters.append(f"({port_filter})")
            
        if filters:
            return " or ".join(filters)
        return None
        
    def is_packet_from_process(self, packet):
        """Проверка, принадлежит ли пакет нашему процессу"""
        try:
            # Здесь нужно более сложное сопоставление
            # В реальности потребуется использовать Windows Filtering Platform
            # Для упрощения будем использовать информацию о портах
            
            if hasattr(packet, 'src_port') and hasattr(packet, 'dst_port'):
                for conn in self.connections:
                    if conn['laddr'] != "N/A":
                        try:
                            local_port = int(conn['laddr'].split(':')[1])
                            if packet.src_port == local_port or packet.dst_port == local_port:
                                return True
                        except:
                            pass
                            
        except Exception as e:
            pass
        return False
        
    def is_packet_relevant(self, packet, addr):
        """Проверка релевантности пакета (для raw socket)"""
        try:
            # Простой парсинг IP заголовка
            ip_header = packet[0:20]
            iph = struct.unpack('!BBHHHBBH4s4s', ip_header)
            
            protocol = iph[6]
            src_ip = socket.inet_ntoa(iph[8])
            dst_ip = socket.inet_ntoa(iph[9])
            
            if protocol == 6:  # TCP
                tcp_header = packet[20:40]
                tcph = struct.unpack('!HHLLBBHHH', tcp_header)
                src_port = tcph[0]
                dst_port = tcph[1]
                
                # Проверяем по портам
                for conn in self.connections:
                    if conn['laddr'] != "N/A":
                        try:
                            local_port = int(conn['laddr'].split(':')[1])
                            if src_port == local_port or dst_port == local_port:
                                return True
                        except:
                            pass
                            
        except Exception as e:
            pass
        return False
        
    def process_packet(self, packet):
        """Обработка захваченного пакета"""
        try:
            # Сохраняем информацию о пакете
            packet_info = {
                'timestamp': datetime.now(),
                'src_ip': packet.src_addr if hasattr(packet, 'src_addr') else 'unknown',
                'dst_ip': packet.dst_addr if hasattr(packet, 'dst_addr') else 'unknown',
                'src_port': packet.src_port if hasattr(packet, 'src_port') else 0,
                'dst_port': packet.dst_port if hasattr(packet, 'dst_port') else 0,
                'protocol': packet.protocol if hasattr(packet, 'protocol') else 'unknown',
                'length': len(packet.raw) if hasattr(packet, 'raw') else 0
            }
            
            self.captured_packets.append(packet_info)
            
            # Логируем важные пакеты
            if packet_info['dst_port'] in [9946, 18300, 25200] or packet_info['src_port'] in [9946, 18300, 25200]:
                self.log(f"ПАКЕТ: {packet_info['src_ip']}:{packet_info['src_port']} -> "
                        f"{packet_info['dst_ip']}:{packet_info['dst_port']} "
                        f"({packet_info['length']} bytes)")
                        
            # Ограничиваем размер истории
            if len(self.captured_packets) > 1000:
                self.captured_packets = self.captured_packets[-1000:]
                
        except Exception as e:
            self.log(f"Ошибка обработки пакета: {e}")
            
    def log_packet(self, packet, addr):
        """Логирование пакета (упрощенная версия)"""
        try:
            packet_info = f"Пакет от {addr[0]}:{addr[1]}, размер: {len(packet)} байт"
            if len(packet) > 0:
                packet_info += f", первые байты: {packet[:20].hex()}"
            self.log(packet_info)
        except:
            pass
            
    def inject_packet(self, packet_data, dest_addr):
        """Инжектирование пакета в поток процесса"""
        try:
            # Создаем raw socket для отправки
            sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_RAW)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
            
            # Отправляем пакет
            sock.sendto(packet_data, dest_addr)
            self.log(f"Инжектирован пакет в {dest_addr}")
            
        except Exception as e:
            self.log(f"Ошибка инжектирования: {e}")
            
    def redirect_traffic(self, original_port, new_port):
        """Перенаправление трафика с одного порта на другой"""
        self.log(f"Настройка перенаправления: порт {original_port} -> {new_port}")
        
        # Здесь можно использовать netsh для перенаправления портов
        try:
            import subprocess
            
            # Добавляем правило перенаправления
            cmd = f'netsh interface portproxy add v4tov4 listenport={original_port} ' \
                  f'listenaddress=0.0.0.0 connectport={new_port} connectaddress=127.0.0.1'
                  
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log(f"Перенаправление порта {original_port} настроено")
            else:
                self.log(f"Ошибка настройки перенаправления: {result.stderr}")
                
        except Exception as e:
            self.log(f"Не удалось настроить перенаправление: {e}")
            
    def remove_port_forwarding(self):
        """Удаление правил перенаправления"""
        try:
            import subprocess
            cmd = 'netsh interface portproxy reset'
            subprocess.run(cmd, shell=True)
            self.log("Правила перенаправления удалены")
        except:
            pass
            
    def stop(self):
        """Остановка мониторинга"""
        self.running = False
        self.remove_port_forwarding()
        self.log("Мониторинг остановлен")
        
    def log(self, message):
        """Логирование"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] [PROCESS] {message}"
        print(log_msg)
        
        if self.gui:
            self.gui.log(log_msg)

class ProcessMonitorGUI:
    """GUI для мониторинга процесса"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("BF4 Process Traffic Monitor v1.0")
        self.root.geometry("900x600")
        
        self.monitor = None
        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель
        control_frame = ttk.LabelFrame(self.root, text="Управление", padding=10)
        control_frame.pack(fill="x", padx=10, pady=5)
        
        # Имя процесса
        ttk.Label(control_frame, text="Имя процесса:").grid(row=0, column=0, padx=5)
        self.process_name_var = tk.StringVar(value="bf4_Server_Final.exe")
        process_entry = ttk.Entry(control_frame, textvariable=self.process_name_var, width=30)
        process_entry.grid(row=0, column=1, padx=5)
        
        # Кнопки
        self.start_btn = ttk.Button(control_frame, text="Начать мониторинг", 
                                    command=self.start_monitoring)
        self.start_btn.grid(row=0, column=2, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="Остановить", 
                                   command=self.stop_monitoring, state="disabled")
        self.stop_btn.grid(row=0, column=3, padx=5)
        
        # Статус
        self.status_label = ttk.Label(control_frame, text="Статус: Ожидание", foreground="orange")
        self.status_label.grid(row=0, column=4, padx=20)
        
        # Информация о процессе
        info_frame = ttk.LabelFrame(self.root, text="Информация о процессе", padding=10)
        info_frame.pack(fill="x", padx=10, pady=5)
        
        self.process_info = tk.Text(info_frame, height=4, width=60)
        self.process_info.pack(fill="x")
        
        # Таблица соединений
        conn_frame = ttk.LabelFrame(self.root, text="Активные соединения", padding=10)
        conn_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("local", "remote", "status", "protocol")
        self.conn_tree = ttk.Treeview(conn_frame, columns=columns, show="headings", height=6)
        
        self.conn_tree.heading("local", text="Локальный адрес")
        self.conn_tree.heading("remote", text="Удаленный адрес")
        self.conn_tree.heading("status", text="Статус")
        self.conn_tree.heading("protocol", text="Протокол")
        
        self.conn_tree.column("local", width=150)
        self.conn_tree.column("remote", width=150)
        self.conn_tree.column("status", width=100)
        self.conn_tree.column("protocol", width=80)
        
        scrollbar = ttk.Scrollbar(conn_frame, orient="vertical", command=self.conn_tree.yview)
        self.conn_tree.configure(yscrollcommand=scrollbar.set)
        
        self.conn_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Кнопка обновления
        ttk.Button(conn_frame, text="Обновить", command=self.refresh_connections).pack(pady=5)
        
        # Захваченные пакеты
        packets_frame = ttk.LabelFrame(self.root, text="Захваченные пакеты", padding=10)
        packets_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("time", "src", "dst", "length")
        self.packets_tree = ttk.Treeview(packets_frame, columns=columns, show="headings", height=8)
        
        self.packets_tree.heading("time", text="Время")
        self.packets_tree.heading("src", text="Источник")
        self.packets_tree.heading("dst", text="Назначение")
        self.packets_tree.heading("length", text="Размер")
        
        self.packets_tree.column("time", width=100)
        self.packets_tree.column("src", width=200)
        self.packets_tree.column("dst", width=200)
        self.packets_tree.column("length", width=80)
        
        packets_scrollbar = ttk.Scrollbar(packets_frame, orient="vertical", command=self.packets_tree.yview)
        self.packets_tree.configure(yscrollcommand=packets_scrollbar.set)
        
        self.packets_tree.pack(side="left", fill="both", expand=True)
        packets_scrollbar.pack(side="right", fill="y")
        
        # Лог
        log_frame = ttk.LabelFrame(self.root, text="Лог событий", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8)
        self.log_text.pack(fill="both", expand=True)
        
        # Запускаем обновление интерфейса
        self.update_ui()
        
    def start_monitoring(self):
        """Запуск мониторинга"""
        try:
            self.monitor = ProcessTrafficMonitor(
                process_name=self.process_name_var.get(),
                gui=self
            )
            
            # Запускаем мониторинг
            self.monitor.start_monitoring()
            
            # Настраиваем перенаправление портов
            self.monitor.redirect_traffic(18300, 18300)  # FESL
            self.monitor.redirect_traffic(9946, 9946)    # Blaze
            
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.status_label.config(text="Статус: Мониторинг", foreground="green")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить мониторинг: {e}")
            
    def stop_monitoring(self):
        """Остановка мониторинга"""
        if self.monitor:
            self.monitor.stop()
            
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_label.config(text="Статус: Остановлен", foreground="red")
        
    def refresh_connections(self):
        """Обновление списка соединений"""
        if self.monitor and self.monitor.connections:
            # Очищаем текущий список
            for item in self.conn_tree.get_children():
                self.conn_tree.delete(item)
                
            # Добавляем соединения
            for conn in self.monitor.connections:
                self.conn_tree.insert("", "end", values=(
                    conn['laddr'],
                    conn['raddr'],
                    conn['status'],
                    conn['type']
                ))
                
            # Обновляем информацию о процессе
            if self.monitor.process:
                self.process_info.delete(1.0, tk.END)
                self.process_info.insert(tk.END,
                    f"PID: {self.monitor.process_pid}\n"
                    f"Имя: {self.monitor.process_name}\n"
                    f"Соединений: {len(self.monitor.connections)}\n"
                    f"Захвачено пакетов: {len(self.monitor.captured_packets)}"
                )
                
    def update_ui(self):
        """Периодическое обновление UI"""
        if self.monitor and self.monitor.running:
            self.refresh_connections()
            
            # Обновляем список пакетов
            for item in self.packets_tree.get_children():
                self.packets_tree.delete(item)
                
            for packet in self.monitor.captured_packets[-20:]:  # Последние 20 пакетов
                self.packets_tree.insert("", "end", values=(
                    packet['timestamp'].strftime("%H:%M:%S"),
                    f"{packet['src_ip']}:{packet['src_port']}",
                    f"{packet['dst_ip']}:{packet['dst_port']}",
                    f"{packet['length']} bytes"
                ))
                
        # Обновляем каждые 2 секунды
        self.root.after(2000, self.update_ui)
        
    def log(self, message):
        """Добавление сообщения в лог"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
    
    app = ProcessMonitorGUI()
    app.run()