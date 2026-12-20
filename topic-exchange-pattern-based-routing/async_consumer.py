import asyncio

import aio_pika

if __package__:
    from . import routing
else:
    import routing


async def consume(role: str) -> None:
    pattern = routing.BINDINGS[role]
    async with await routing.connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            routing.EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=routing.EXCHANGE_DURABLE
        )
        queue = await channel.declare_queue(exclusive=True)
        await queue.bind(exchange, routing_key=pattern)
        async with queue.iterator(no_ack=True) as messages:
            print(f'[{role}] Listening on {queue.name} for {pattern}', flush=True)
            async for message in messages:
                text = message.body.decode('utf-8', errors='replace')
                print(f'[{role}] {text}', flush=True)


def run(role: str) -> None:
    try:
        asyncio.run(consume(role))
    except KeyboardInterrupt:
        print('Stopped.')
