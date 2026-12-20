import argparse
import asyncio

if __package__:
    from . import alert_config as config
else:
    import alert_config as config


async def main(name: str) -> None:
    async with await config.connect_async() as connection:
        channel = await connection.channel()
        exchange = await config.declare_exchange(channel)
        queue = await config.bind_operator(channel, exchange, name)
        async with queue.iterator() as reports:
            print(f'[{name}] Listening on {queue.name} for {config.OPERATORS[name]}', flush=True)
            async for report in reports:
                async with report.process():
                    text = report.body.decode('utf-8', errors='replace')
                    print(f'[{name}] {text}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Receive city reports for one operator.')
    parser.add_argument('name', choices=config.OPERATORS)
    args = parser.parse_args()
    try:
        asyncio.run(main(args.name))
    except KeyboardInterrupt:
        print('Stopped.')
