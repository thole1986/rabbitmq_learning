import asyncio

import aio_pika

if __package__:
    from . import reliable as lab
else:
    import reliable as lab


async def main():
    keys = lab.parse_keys()
    async with await lab.connect_async() as connection:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
        exchange, _ = await lab.declare_async(channel)
        for key in keys:
            body = lab.MESSAGES[key]
            await exchange.publish(
                aio_pika.Message(body=body.encode(), delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
                routing_key=key, mandatory=True, timeout=10,
            )
            print(f'[CONFIRMED] {key} {body}', flush=True)


if __name__ == '__main__':
    asyncio.run(main())
