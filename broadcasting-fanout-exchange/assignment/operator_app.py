import argparse
import asyncio

import aio_pika

if __package__:
    from .alert_config import EXCHANGE_NAME, connect_async
else:
    from alert_config import EXCHANGE_NAME, connect_async


async def main(name: str) -> None:
    async with await connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.FANOUT)

        # Each running app needs a separate queue to get its own copy.
        queue = await channel.declare_queue(exclusive=True)
        await queue.bind(exchange, routing_key='')
        async with queue.iterator() as alerts:
            print(f'[{name}] Listening on {queue.name}. Press Ctrl+C to stop.', flush=True)
            async for alert in alerts:
                async with alert.process():
                    text = alert.body.decode('utf-8', errors='replace')
                    print(f'[{name}] [ALERT] {text}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Receive city alerts on an operator device.')
    parser.add_argument('name', nargs='?', default='Operator', help='Display name')
    args = parser.parse_args()
    try:
        asyncio.run(main(args.name))
    except KeyboardInterrupt:
        print('Stopped.')
