import asyncio

import aio_pika

if not __package__:
    from _bootstrap import setup_package

    __package__ = setup_package()

from rabbitmq_config import connect_async
from . import EXCHANGE_NAME, MESSAGES


async def main() -> None:
    async with await connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.FANOUT)

        for message in MESSAGES:
            await exchange.publish(
                aio_pika.Message(body=message.encode()), routing_key='', mandatory=False
            )
            print(f'[x] Sent {message}')


if __name__ == '__main__':
    asyncio.run(main())
