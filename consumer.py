import asyncio
import os
import struct
import aio_pika

# --- Ваша оригинальная логика десериализации (без изменений) ---
class DeserializationResult:
    def __init__(self, value: int, remaining_bytes: bytes):
        self.value = value                  
        self.remaining_bytes = remaining_bytes  

class CustomInt:
    def __init__(self, size: int, value: int = 0):
        self.size = size 
        self.value = value 

    def from_bin(self, data: bytes) -> DeserializationResult:
        if len(data) < self.size:
            raise ValueError(f"Недостаточно байт! Ожидалось: {self.size}, пришло: {len(data)}")
            
        formats = {1: '>B', 2: '>H', 4: '>I'}        
        fmt = formats[self.size]
        
        bytes_to_parse = data[:self.size]
        remaining_bytes = data[self.size:]
        
        self.value, = struct.unpack(fmt, bytes_to_parse)
        return DeserializationResult(value=self.value, remaining_bytes=remaining_bytes)
# -----------------------------------------------------------------

# Эта функция будет автоматически вызываться на КАЖДОЕ новое сообщение из RabbitMQ
async def on_message_received(message: aio_pika.IncomingMessage):
    # Контекстный менеджер message.process автоматически сделает "ack" (подтверждение),
    # когда код внутри блока выполнится без ошибок. Если будет ошибка — сообщение вернется в очередь.
    async with message.process():
        # Достаем id датчика, который мы положили в headers на стороне продюсера
        sensor_id = message.headers.get("sensor_id", "Unknown")
        
        # Получаем сырые байты из тела сообщения
        packet = message.body
        
        # Запускаем ваш класс-приемник
        receiver = CustomInt(size=1)
        result = receiver.from_bin(packet)
        
        print(f"⚙️ Менеджер очередей | Получен пакет от Датчика {sensor_id}")
        print(f"   Входные байты:     {packet}")
        print(f"   Десериализация:    {result.value}")
        print(f"   Вырезанный остаток: {result.remaining_bytes}\n")

async def start_consumer():
    # Читаем URL из окружения Docker, либо берем дефолтный localhost
    rmq_url = os.getenv("AMQP_URL", "amqp://guest:guest@localhost/")
    connection = await aio_pika.connect_robust(rmq_url)
    
    channel = await connection.channel()
    
    # Устанавливаем prefetch_count=1. Это значит, что этот воркер берет строго
    # по одному сообщению за раз. Пока не обработает — второе не берет.
    await channel.set_qos(prefetch_count=1)
    
    # 2. Объявляем ту же самую очередь
    queue = await channel.declare_queue("telemetry_queue", durable=True)
    
    print("🚀 Consumer запущен и слушает очередь 'telemetry_queue'. Нажмите Ctrl+C для выхода...")
    
    # 3. Регистрируем функцию обратного вызова (callback) на чтение очереди
    await queue.consume(on_message_received)
    
    # Заставляем программу спать бесконечно, пока работает consume в фоне
    try:
        await asyncio.Future()
    finally:
        await connection.close()

if __name__ == '__main__':
    try:
        asyncio.run(start_consumer())
    except KeyboardInterrupt:
        print("\n🛑 Воркер остановлен.")
