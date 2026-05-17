import asyncio
import random
import struct

class DeserializationResult:
    """
    Кастомный класс-контейнер для результатов десериализации.
    Используется как единый выходной параметр, чтобы не возвращать сырые кортежи.
    """
    def __init__(self, value: int, remaining_bytes: bytes):
        self.value = value                  # Распакованное число
        self.remaining_bytes = remaining_bytes  # Остаток байтовой строки


class CustomInt:
    """Класс для сериализации и десериализации числовых полей фиксированного размера."""


    def __init__(self, size: int, value: int = 0):
        """
        Инициализирует числовой параметр протокола.
        
        :param size: Количество байт под число (1, 2 или 4)
        :param value: Начальное значение (дефолтное состояние)
        """
        self.size = size 
        self.value = value 


    def to_bin(self) -> bytes:
        """
        Упаковывает текущее числовое значение объекта в байтовую строку.
        
        :return: Набор байт в сетевом порядке согласно self.size.
        """
        return struct.pack({1: '>B', 2: '>H', 4: '>I'}[self.size], self.value)


    def from_bin(self, data: bytes) -> DeserializationResult:
        """
        Десериализует число из входящего бинарного потока.
        
        Безопасно отрезает кусок байт под размер текущего типа данных,
        а оставшуюся часть строки возвращает для следующих шагов разбора.
        
        :param data: Входящий массив байт (может быть длиннее размера типа).
        :raises ValueError: Если длина входных байт меньше размера self.size.
        :return: Объект DeserializationResult с числом и остатком потока.
        """
        if len(data) < self.size:
            raise ValueError(f"Недостаточно байт! Ожидалось: {self.size}, пришло: {len(data)}")
            
        formats = {1: '>B', 2: '>H', 4: '>I'}        
        fmt = formats[self.size]
        
        bytes_to_parse = data[:self.size]
        remaining_bytes = data[self.size:]
        
        self.value, = struct.unpack(fmt, bytes_to_parse)
        return DeserializationResult(value=self.value, remaining_bytes=remaining_bytes)


async def fetch_sensor(sensor_id: int):
    """
    Имитирует опрос физического датчика с конкурентной задержкой.
    
    :param sensor_id: Уникальный идентификатор опрашиваемого датчика.
    :return: Кортеж, содержащий ID датчика и время его ожидания (значение).
    """
    d = random.randint(1, 5)
    await asyncio.sleep(d)
    return sensor_id, d


async def main():
    print("🚀 Старт опроса датчика...")
    tasks = [fetch_sensor(i) for i in range(1, 6)]
    receiver = CustomInt(size=1)
    
    for coro in asyncio.as_completed(tasks):
        sensor_id, number = await coro
        tx = CustomInt(size=1, value=number)
        packet = tx.to_bin() + b'\xaa\xbb\xcc'
        result = receiver.from_bin(packet)
        
        print(f"⏱️ Датчик {sensor_id} | Сериализация: {number}с")
        print(f"   Входные байты:     {packet}")
        print(f"   Десериализация:    {result.value}")
        print(f"   Вырезанный остаток: {result.remaining_bytes}\n")


if __name__ == '__main__':
    asyncio.run(main())
