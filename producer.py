import asyncio
import random
import struct
import aio_pika  # Импортируем библиотеку для работы с RMQ

# --- Оставляем вашу неизменную логику сериализации ---
class CustomInt:
    def __init__(self, size: int, value: int = 0):
        self.size = size 
        self.value = value 

    def to_bin(self) -> bytes:
        return struct.pack({1: '>B', 2: '>H', 4: '>I'}[self.size], self.value)

async def fetch_sensor(sensor_id: int):
    d = random.randint(1, 5)
    await asyncio.sleep(d)
    return sensor_id, d
# -----------------------------------------------------

async def send_telemetry():
    # 1. Подключаемся к брокеру (используем стандартные гостевые доступы)
    connection = await aio_pika.connect_robust("amqp://guest:guest@localhost/")
    
    # 2. Открываем канал внутри соединения (канал — это легкий поток для команд)
    channel = await connection.channel()
    
    # 3. Объявляем очередь. Если её нет на сервере — RabbitMQ её создаст.
    # durable=True означает, что очередь не пропадет при перезапуске брокера.
    queue_name = "telemetry_queue"
    await channel.declare_queue(queue_name, durable=True)
    
    print("🚀 Старт опроса датчиков и отправки в RabbitMQ...")
    
    # Имитируем генерацию задач как в вашем исходнике
    tasks = [fetch_sensor(i) for i in range(1, 6)]
    
    # Тоже используем as_completed, чтобы отправлять данные по мере готовности
    for coro in asyncio.as_completed(tasks):
        sensor_id, number = await coro
        
        # Ваша логика упаковки
        tx = CustomInt(size=1, value=number)
        packet = tx.to_bin() + b'\xaa\xbb\xcc'
        
        # Подготавливаем сообщение для RabbitMQ. 
        # Добавляем индификатор датчика в заголовки (headers), чтобы не терять контекст
        message = aio_pika.Message(
            body=packet,
            headers={"sensor_id": sensor_id} 
        )
        
        # 4. Публикуем сообщение в дефолтный обменник (Exchange), 
        # указывая имя очереди в качестве ключа маршрутизации (routing_key)
        await channel.default_exchange.publish(
            message,
            routing_key=queue_name
        )
        print(f"📡 Датчик {sensor_id} готов! Пакет {packet} отправлен в очередь '{queue_name}'")
        
    # 5. Закрываем за собой соединение перед выходом из программы
    await connection.close()

if __name__ == '__main__':
    asyncio.run(send_telemetry())
