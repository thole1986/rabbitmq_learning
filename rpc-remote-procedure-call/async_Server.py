import asyncio

import aio_pika

if __package__:
    from . import rpc_config as rpc
else:
    import rpc_config as rpc


async def on_request(channel, request):
    reply = rpc.make_reply(request.body, request.reply_to, request.correlation_id)
    if reply is None:
        await request.reject(requeue=False)
        return

    async with request.process(requeue=True):
        try:
            await channel.default_exchange.publish(
                aio_pika.Message(body=reply, correlation_id=request.correlation_id),
                routing_key=request.reply_to, mandatory=True,
            )
        except aio_pika.exceptions.PublishError:
            # The client disconnected. Finish this request instead of retrying forever.
            print('[SKIP] Reply queue is gone.', flush=True)


async def main():
    async with await rpc.connect_async() as connection:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue(rpc.SERVER_QUEUE, durable=True)
        async with queue.iterator() as requests:
            print(f'Awaiting RPC requests on {queue.name}', flush=True)
            async for request in requests:
                await on_request(channel, request)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
