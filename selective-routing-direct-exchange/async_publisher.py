import asyncio

import aio_pika

if __package__:
    from .routing import EXCHANGE_NAME, connect_async, parse_messages
else:
    from routing import EXCHANGE_NAME, connect_async, parse_messages


async def main() -> None:
    messages = parse_messages()
    async with await connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.DIRECT)

        for key, text in messages:
            # Other intentionally has no matching binding.
            await exchange.publish(
                aio_pika.Message(body=text.encode('utf-8')), routing_key=key, mandatory=False
            )
            print(f'[Sent] {key}: {text}')


if __name__ == '__main__':
    asyncio.run(main())
