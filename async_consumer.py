import asyncio

import aio_pika

from rabbitmq_config import connect_async


async def callback(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    print(f" [x] Received {message.body}")


async def main(queue_name: str = 'hello') -> None:
    connection: aio_pika.abc.AbstractRobustConnection = await connect_async()
    async with connection:
        channel: aio_pika.abc.AbstractRobustChannel = await connection.channel()
        queue: aio_pika.abc.AbstractRobustQueue = await channel.declare_queue(
            queue_name, durable=True
        )
        await queue.consume(callback, no_ack=True)
        print(' [*] Waiting for messages. To exit press CTRL+C')
        await asyncio.Future()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Interrupted')
