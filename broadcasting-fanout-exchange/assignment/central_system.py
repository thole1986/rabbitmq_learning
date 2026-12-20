import asyncio

import aio_pika

if __package__:
    from .alert_config import EXCHANGE_NAME, QUEUE_NAME, connect_async
else:
    from alert_config import EXCHANGE_NAME, QUEUE_NAME, connect_async


async def main() -> None:
    async with await connect_async() as connection:
        channel = await connection.channel(publisher_confirms=True)
        await channel.set_qos(prefetch_count=1)
        inbox = await channel.declare_queue(QUEUE_NAME, durable=True)
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.FANOUT)

        async with inbox.iterator() as alerts:
            print(f'Forwarding {QUEUE_NAME} -> {EXCHANGE_NAME}. Press Ctrl+C to stop.', flush=True)
            async for alert in alerts:
                # Acknowledge the incoming alert only after the broker confirms publication.
                async with alert.process(requeue=True):
                    await exchange.publish(
                        aio_pika.Message(body=alert.body),
                        routing_key='',
                        mandatory=False,
                    )


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
