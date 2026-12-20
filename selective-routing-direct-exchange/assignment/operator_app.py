import argparse
import asyncio

import aio_pika

if __package__:
    from . import alert_config as config
else:
    import alert_config as config


async def main(name: str) -> None:
    category = config.OPERATORS[name]
    async with await config.connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            config.EXCHANGE_NAME, aio_pika.ExchangeType.DIRECT, durable=True
        )
        queue = await config.bind_category(channel, exchange, category)
        async with queue.iterator() as reports:
            print(f'[{name}] Listening on {queue.name}', flush=True)
            async for report in reports:
                async with report.process():
                    text = report.body.decode('utf-8', errors='replace')
                    print(f'[{name}] {text}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Listen for one category of city reports.')
    parser.add_argument('name', choices=config.OPERATORS)
    args = parser.parse_args()
    try:
        asyncio.run(main(args.name))
    except KeyboardInterrupt:
        print('Stopped.')
