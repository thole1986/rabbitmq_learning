import asyncio

from rabbitmq_config import connect_async
from . import QUEUE_NAME


async def main():
    async with await connect_async() as connection:
        channel = await connection.channel()
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        async with queue.iterator() as alerts:
            print('Waiting for alerts. Press Ctrl+C to stop.', flush=True)
            async for message in alerts:
                async with message.process():
                    print('[ALERT]', message.body.decode('utf-8', errors='replace'), flush=True)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
