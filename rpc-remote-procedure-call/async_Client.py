import asyncio
from uuid import uuid4

import aio_pika

if __package__:
    from . import rpc_config as rpc
else:
    import rpc_config as rpc


class FactRPCClient:
    def __init__(self, channel, queue_name: str):
        self.channel = channel
        self.queue_name = queue_name
        self.pending: dict[str, asyncio.Future] = {}

    async def on_response(self, message):
        async with message.process():
            future = self.pending.pop(message.correlation_id, None)
            if future is not None and not future.done():
                future.set_result(message.body)

    async def call(self, n: int) -> int:
        correlation_id = str(uuid4())
        future = asyncio.get_running_loop().create_future()
        self.pending[correlation_id] = future
        try:
            async with asyncio.timeout(rpc.TIMEOUT):
                await self.channel.default_exchange.publish(
                    aio_pika.Message(
                        body=str(n).encode(), reply_to=self.queue_name,
                        correlation_id=correlation_id, expiration=rpc.TIMEOUT,
                    ),
                    routing_key=rpc.SERVER_QUEUE,
                )
                return rpc.read_reply(await future)
        finally:
            self.pending.pop(correlation_id, None)


async def main():
    numbers = rpc.parse_numbers()
    async with await rpc.connect_async() as connection:
        channel = await connection.channel(on_return_raises=True)
        await channel.declare_queue(rpc.SERVER_QUEUE, durable=True)
        replies = await channel.declare_queue(exclusive=True)
        client = FactRPCClient(channel, replies.name)
        await replies.consume(client.on_response)
        for n in numbers:
            print(f'Requesting Fact({n})', flush=True)
            try:
                result = await client.call(n)
            except TimeoutError:
                raise SystemExit(f'No reply for Fact({n}) after {rpc.TIMEOUT}s.') from None
            print(f'Got the response {result}')


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped.')
