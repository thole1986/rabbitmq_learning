import asyncio

import aio_pika

if __package__:
    from . import routing
else:
    import routing


async def main() -> None:
    messages = routing.parse_messages()
    async with await routing.connect_async() as connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            routing.EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=routing.EXCHANGE_DURABLE
        )
        for key, text in messages:
            # Some events intentionally match no subscriber.
            await exchange.publish(
                aio_pika.Message(body=text.encode('utf-8')), routing_key=key, mandatory=False
            )
            print(f'[Sent] {text}')


if __name__ == '__main__':
    asyncio.run(main())
