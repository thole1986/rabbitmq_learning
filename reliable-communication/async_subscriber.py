import asyncio
import random

if __package__:
    from . import reliable as lab
else:
    import reliable as lab


async def main():
    async with await lab.connect_async() as connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        _, queue = await lab.declare_async(channel)
        async with queue.iterator() as messages:
            print(f'[*] Listening as subscriber {random.randint(1, 100)}', flush=True)
            async for message in messages:
                async with message.process(requeue=True):
                    text = message.body.decode()
                    print(f'[WORK] {message.routing_key} {text} redelivered={message.redelivered}', flush=True)
                    await asyncio.sleep(lab.WORK_SECONDS)
                print(f'[ACK] {text}', flush=True)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
