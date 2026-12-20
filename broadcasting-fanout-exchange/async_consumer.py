import asyncio

import aio_pika

if not __package__:
    from _bootstrap import setup_package

    __package__ = setup_package()

from rabbitmq_config import connect_async
from . import EXCHANGE_NAME


async def callback(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    print(f'[x] Received {message.body.decode(errors="replace")}', flush=True)


async def main() -> None:
    async with await connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.FANOUT)

        # Each subscriber needs its own queue to receive every broadcast.
        queue = await channel.declare_queue(exclusive=True)
        await queue.bind(exchange, routing_key='')
        await queue.consume(callback, no_ack=True)
        print(f'[*] Listening on {queue.name}. Press Ctrl+C to stop.', flush=True)
        await asyncio.Future()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
