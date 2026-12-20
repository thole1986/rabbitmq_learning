import argparse
import asyncio

import aio_pika

if not __package__:
    import sys
    from pathlib import Path

    folder = Path(__file__).resolve().parent
    sys.path.insert(0, str(folder.parent))
    __package__ = folder.name

from rabbitmq_config import connect_async
from . import QUEUE_NAME


async def send_alert(text: str):
    async with await connect_async() as connection:
        channel = await connection.channel()
        await channel.declare_queue(QUEUE_NAME, durable=True)
        message = aio_pika.Message(
            body=text.encode('utf-8'),
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await channel.default_exchange.publish(message, routing_key=QUEUE_NAME)
        print('[SENT]', text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Send one city alert.')
    parser.add_argument('message', help='Alert text')
    args = parser.parse_args()
    if not args.message.strip():
        parser.error('Alert text cannot be empty.')
    asyncio.run(send_alert(args.message.strip()))
