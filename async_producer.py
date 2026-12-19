import asyncio

import aio_pika

from rabbitmq_config import connect_async


async def main(queue_name: str = 'hello') -> None:
    connection: aio_pika.abc.AbstractRobustConnection = await connect_async()
    async with connection:
        channel: aio_pika.abc.AbstractRobustChannel = await connection.channel()
        await channel.declare_queue(queue_name, durable=True)
        await channel.default_exchange.publish(
            aio_pika.Message(body=b'Hello World!'),
            routing_key=queue_name,
        )
        print(" [x] Sent 'Hello World!'")


if __name__ == '__main__':
    asyncio.run(main())
