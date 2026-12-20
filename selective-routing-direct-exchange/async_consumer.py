import asyncio

import aio_pika

if __package__:
    from .routing import BINDINGS, EXCHANGE_NAME, connect_async
else:
    from routing import BINDINGS, EXCHANGE_NAME, connect_async


async def consume(role: str) -> None:
    keys = BINDINGS[role]
    async with await connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.DIRECT)
        queue = await channel.declare_queue(exclusive=True)
        for key in keys:
            await queue.bind(exchange, routing_key=key)

        async with queue.iterator(no_ack=True) as messages:
            print(f'[{role}] Listening on {queue.name} for {", ".join(keys)}', flush=True)
            async for message in messages:
                text = message.body.decode('utf-8', errors='replace')
                print(f'[{role}] {message.routing_key}: {text}', flush=True)


def run(role: str) -> None:
    try:
        asyncio.run(consume(role))
    except KeyboardInterrupt:
        print('Stopped.')
