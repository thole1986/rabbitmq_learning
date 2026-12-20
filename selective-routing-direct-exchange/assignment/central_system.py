import asyncio

import aio_pika

if __package__:
    from . import alert_config as config
else:
    import alert_config as config


async def main() -> None:
    async with await config.connect_async() as connection:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
        await channel.set_qos(prefetch_count=1)
        inbox = await channel.declare_queue(config.QUEUE_NAME, durable=True)
        exchange = await channel.declare_exchange(
            config.EXCHANGE_NAME, aio_pika.ExchangeType.DIRECT, durable=True
        )
        # Bind all destinations before consuming, even if an operator is offline.
        for category in config.OPERATORS.values():
            await config.bind_category(channel, exchange, category)

        async with inbox.iterator() as reports:
            print(f'Routing {config.QUEUE_NAME} -> {exchange.name}', flush=True)
            async for report in reports:
                async with report.process(requeue=True):
                    text = report.body.decode('utf-8', errors='replace')
                    category = config.extract_category(text)
                    if category is None:
                        # Acknowledge malformed input so it cannot block the inbox.
                        print('[SKIP] Invalid category or empty report.', flush=True)
                        continue

                    await exchange.publish(
                        aio_pika.Message(
                            body=report.body,
                            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                        ),
                        routing_key=category,
                        mandatory=True,
                    )


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
