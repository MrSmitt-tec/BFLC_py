# utils/tdf_encoder.py
import struct
from enum import IntEnum
from typing import Any, Dict, List, Union
import datetime

class TDFType(IntEnum):
    """Типы данных в TDF формате"""
    INTEGER = 0x01      # 4-байтовое целое
    STRING = 0x02       # UTF-8 строка
    LIST = 0x03         # Список значений
    STRUCT = 0x04       # Структура (вложенный TDF)
    FLOAT = 0x05        # 4-байтовое float
    DOUBLE = 0x06       # 8-байтовое double
    BOOLEAN = 0x07      # 1-байтовый булевый
    DATETIME = 0x08     # 8-байтовый timestamp
    GUID = 0x09         # 16-байтовый GUID
    BLOB = 0x0A         # Бинарные данные
    MAP = 0x0B          # Словарь ключ-значение
    LONG = 0x0C         # 8-байтовое целое
    SHORT = 0x0D        # 2-байтовое целое
    BYTE = 0x0E         # 1-байтовое целое
    VARIANT = 0x0F      # Любой тип

class TDFDecoder:
    """Декодер TDF формата"""
    
    def __init__(self, data: bytes):
        self.data = data
        self.offset = 0
        self.length = len(data)
        
    def decode(self) -> Dict[str, Any]:
        """Декодирование TDF данных в словарь"""
        result = {}
        
        while self.offset < self.length:
            # Читаем тег поля (2 байта)
            if self.offset + 2 > self.length:
                break
                
            tag = struct.unpack('<H', self.data[self.offset:self.offset + 2])[0]
            self.offset += 2
            
            # Читаем тип поля (1 байт)
            if self.offset + 1 > self.length:
                break
                
            value_type = struct.unpack('<B', self.data[self.offset:self.offset + 1])[0]
            self.offset += 1
            
            # Декодируем значение в зависимости от типа
            value = self._decode_value(value_type)
            
            # Сохраняем в результат
            result[f"tag_{tag:04X}"] = {
                'tag': tag,
                'type': TDFType(value_type).name,
                'value': value
            }
            
        return result
    
    def _decode_value(self, value_type: int) -> Any:
        """Декодирование значения по типу"""
        
        if value_type == TDFType.INTEGER:
            # 4-байтовое целое
            if self.offset + 4 > self.length:
                return None
            value = struct.unpack('<I', self.data[self.offset:self.offset + 4])[0]
            self.offset += 4
            return value
            
        elif value_type == TDFType.LONG:
            # 8-байтовое целое
            if self.offset + 8 > self.length:
                return None
            value = struct.unpack('<Q', self.data[self.offset:self.offset + 8])[0]
            self.offset += 8
            return value
            
        elif value_type == TDFType.SHORT:
            # 2-байтовое целое
            if self.offset + 2 > self.length:
                return None
            value = struct.unpack('<H', self.data[self.offset:self.offset + 2])[0]
            self.offset += 2
            return value
            
        elif value_type == TDFType.BYTE:
            # 1-байтовое целое
            if self.offset + 1 > self.length:
                return None
            value = struct.unpack('<B', self.data[self.offset:self.offset + 1])[0]
            self.offset += 1
            return value
            
        elif value_type == TDFType.STRING:
            # Строка: сначала длина (4 байта), потом данные
            if self.offset + 4 > self.length:
                return None
            str_len = struct.unpack('<I', self.data[self.offset:self.offset + 4])[0]
            self.offset += 4
            
            if self.offset + str_len > self.length:
                return None
                
            value = self.data[self.offset:self.offset + str_len].decode('utf-8')
            self.offset += str_len
            return value
            
        elif value_type == TDFType.BOOLEAN:
            # Булево значение (1 байт)
            if self.offset + 1 > self.length:
                return None
            value = struct.unpack('<B', self.data[self.offset:self.offset + 1])[0] != 0
            self.offset += 1
            return value
            
        elif value_type == TDFType.FLOAT:
            # Float (4 байта)
            if self.offset + 4 > self.length:
                return None
            value = struct.unpack('<f', self.data[self.offset:self.offset + 4])[0]
            self.offset += 4
            return value
            
        elif value_type == TDFType.DOUBLE:
            # Double (8 байт)
            if self.offset + 8 > self.length:
                return None
            value = struct.unpack('<d', self.data[self.offset:self.offset + 8])[0]
            self.offset += 8
            return value
            
        elif value_type == TDFType.DATETIME:
            # Дата/время (8 байт timestamp)
            if self.offset + 8 > self.length:
                return None
            timestamp = struct.unpack('<Q', self.data[self.offset:self.offset + 8])[0]
            self.offset += 8
            # Конвертируем в datetime (предполагаем, что это Unix timestamp в миллисекундах)
            return datetime.datetime.fromtimestamp(timestamp / 1000).isoformat()
            
        elif value_type == TDFType.LIST:
            # Список значений
            if self.offset + 4 > self.length:
                return None
            list_length = struct.unpack('<I', self.data[self.offset:self.offset + 4])[0]
            self.offset += 4
            
            if self.offset + 1 > self.length:
                return None
            element_type = struct.unpack('<B', self.data[self.offset:self.offset + 1])[0]
            self.offset += 1
            
            list_values = []
            for _ in range(list_length):
                value = self._decode_value(element_type)
                list_values.append(value)
                
            return list_values
            
        elif value_type == TDFType.STRUCT:
            # Вложенная структура (TDF)
            return self.decode()
            
        elif value_type == TDFType.GUID:
            # GUID (16 байт)
            if self.offset + 16 > self.length:
                return None
            guid_bytes = self.data[self.offset:self.offset + 16]
            self.offset += 16
            # Форматируем как стандартный GUID
            return '-'.join([
                guid_bytes[0:4].hex().upper(),
                guid_bytes[4:6].hex().upper(),
                guid_bytes[6:8].hex().upper(),
                guid_bytes[8:10].hex().upper(),
                guid_bytes[10:16].hex().upper()
            ])
            
        elif value_type == TDFType.BLOB:
            # Бинарные данные
            if self.offset + 4 > self.length:
                return None
            blob_length = struct.unpack('<I', self.data[self.offset:self.offset + 4])[0]
            self.offset += 4
            
            if self.offset + blob_length > self.length:
                return None
                
            value = self.data[self.offset:self.offset + blob_length]
            self.offset += blob_length
            return value.hex()  # Возвращаем как hex строку
            
        elif value_type == TDFType.MAP:
            # Словарь (карта) ключ-значение
            if self.offset + 4 > self.length:
                return None
            map_length = struct.unpack('<I', self.data[self.offset:self.offset + 4])[0]
            self.offset += 4
            
            if self.offset + 2 > self.length:
                return None
            key_type = struct.unpack('<B', self.data[self.offset:self.offset + 1])[0]
            value_type = struct.unpack('<B', self.data[self.offset + 1:self.offset + 2])[0]
            self.offset += 2
            
            map_dict = {}
            for _ in range(map_length):
                key = self._decode_value(key_type)
                value = self._decode_value(value_type)
                map_dict[str(key)] = value
                
            return map_dict
            
        else:
            # Неизвестный тип, пропускаем
            return None

class TDFEncoder:
    """Кодировщик TDF формата"""
    
    def __init__(self):
        self.data = bytearray()
        
    def encode(self, tag: int, value: Any, value_type: int = None) -> bytes:
        """Кодирование одного значения с тегом"""
        result = bytearray()
        
        # Добавляем тег (2 байта)
        result.extend(struct.pack('<H', tag))
        
        if value_type is None:
            # Определяем тип автоматически
            value_type = self._get_type(value)
            
        # Добавляем тип (1 байт)
        result.extend(struct.pack('<B', value_type))
        
        # Добавляем значение
        result.extend(self._encode_value(value, value_type))
        
        return bytes(result)
    
    def encode_struct(self, fields: Dict[int, Any]) -> bytes:
        """Кодирование структуры из нескольких полей"""
        result = bytearray()
        
        for tag, value in fields.items():
            result.extend(self.encode(tag, value))
            
        return bytes(result)
    
    def _encode_value(self, value: Any, value_type: int) -> bytes:
        """Кодирование значения по типу"""
        result = bytearray()
        
        if value_type == TDFType.INTEGER:
            result.extend(struct.pack('<I', int(value)))
            
        elif value_type == TDFType.LONG:
            result.extend(struct.pack('<Q', int(value)))
            
        elif value_type == TDFType.SHORT:
            result.extend(struct.pack('<H', int(value)))
            
        elif value_type == TDFType.BYTE:
            result.extend(struct.pack('<B', int(value)))
            
        elif value_type == TDFType.STRING:
            str_bytes = str(value).encode('utf-8')
            result.extend(struct.pack('<I', len(str_bytes)))
            result.extend(str_bytes)
            
        elif value_type == TDFType.BOOLEAN:
            result.extend(struct.pack('<B', 1 if value else 0))
            
        elif value_type == TDFType.FLOAT:
            result.extend(struct.pack('<f', float(value)))
            
        elif value_type == TDFType.DOUBLE:
            result.extend(struct.pack('<d', float(value)))
            
        elif value_type == TDFType.DATETIME:
            if isinstance(value, datetime.datetime):
                timestamp = int(value.timestamp() * 1000)
            else:
                # Предполагаем, что это уже timestamp
                timestamp = int(value)
            result.extend(struct.pack('<Q', timestamp))
            
        elif value_type == TDFType.LIST:
            result.extend(struct.pack('<I', len(value)))
            if len(value) > 0:
                # Определяем тип элементов
                elem_type = self._get_type(value[0])
                result.extend(struct.pack('<B', elem_type))
                for item in value:
                    result.extend(self._encode_value(item, elem_type))
            else:
                result.extend(struct.pack('<B', TDFType.INTEGER))
                
        elif value_type == TDFType.STRUCT:
            if isinstance(value, dict):
                result.extend(self.encode_struct(value))
            elif isinstance(value, bytes):
                result.extend(value)
                
        elif value_type == TDFType.BLOB:
            if isinstance(value, bytes):
                result.extend(struct.pack('<I', len(value)))
                result.extend(value)
            elif isinstance(value, str):
                # Предполагаем, что это hex строка
                blob_bytes = bytes.fromhex(value)
                result.extend(struct.pack('<I', len(blob_bytes)))
                result.extend(blob_bytes)
                
        elif value_type == TDFType.MAP:
            if isinstance(value, dict):
                result.extend(struct.pack('<I', len(value)))
                if len(value) > 0:
                    # Определяем типы ключа и значения
                    first_key = next(iter(value.keys()))
                    first_val = next(iter(value.values()))
                    key_type = self._get_type(first_key)
                    val_type = self._get_type(first_val)
                    result.extend(struct.pack('<BB', key_type, val_type))
                    
                    for k, v in value.items():
                        result.extend(self._encode_value(k, key_type))
                        result.extend(self._encode_value(v, val_type))
                        
        return bytes(result)
    
    def _get_type(self, value: Any) -> int:
        """Определение типа TDF для значения"""
        if isinstance(value, bool):
            return TDFType.BOOLEAN
        elif isinstance(value, int):
            if value < 256:
                return TDFType.BYTE
            elif value < 65536:
                return TDFType.SHORT
            elif value < 4294967296:
                return TDFType.INTEGER
            else:
                return TDFType.LONG
        elif isinstance(value, float):
            return TDFType.FLOAT
        elif isinstance(value, str):
            return TDFType.STRING
        elif isinstance(value, (bytes, bytearray)):
            return TDFType.BLOB
        elif isinstance(value, datetime.datetime):
            return TDFType.DATETIME
        elif isinstance(value, list):
            return TDFType.LIST
        elif isinstance(value, dict):
            # Проверяем, все ли ключи целые числа (структура) или любые (карта)
            if all(isinstance(k, int) for k in value.keys()):
                return TDFType.STRUCT
            else:
                return TDFType.MAP
        else:
            # По умолчанию - строка
            return TDFType.STRING