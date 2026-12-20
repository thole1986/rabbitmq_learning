from concurrent.futures import Future
from contextlib import closing
from threading import Lock
from uuid import uuid4

import pika

if __package__:
    from . import rpc_config as rpc
else:
    import rpc_config as rpc


class FactRPCClient:
    def __init__(self):
        self.pending: dict[str, Future] = {}
        self.lock = Lock()
        self.connection = rpc.connect()
        self.channel = self.connection.channel()
        self.channel.queue_declare(queue=rpc.SERVER_QUEUE, durable=True)
        self.queue_name = self.channel.queue_declare(queue='', exclusive=True).method.queue
        self.channel.basic_consume(queue=self.queue_name, on_message_callback=self.on_response)

    def on_response(self, ch, method, props, body):
        # Pika dispatches replies on a worker thread.
        with self.lock:
            future = self.pending.pop(props.correlation_id, None)
        if future is not None:
            future.set_result(body)
        ch.basic_ack(delivery_tag=method.delivery_tag)

    def call(self, n: int) -> int:
        correlation_id = str(uuid4())
        future = Future()
        with self.lock:
            self.pending[correlation_id] = future
        try:
            self.channel.basic_publish(
                exchange='', routing_key=rpc.SERVER_QUEUE, body=str(n).encode(),
                properties=pika.BasicProperties(
                    reply_to=self.queue_name, correlation_id=correlation_id,
                    expiration=str(rpc.TIMEOUT * 1000),
                ),
            )
            return rpc.read_reply(future.result(timeout=rpc.TIMEOUT))
        finally:
            with self.lock:
                self.pending.pop(correlation_id, None)

    def close(self):
        self.connection.close()


def main():
    numbers = rpc.parse_numbers()
    with closing(FactRPCClient()) as client:
        for n in numbers:
            print(f'Requesting Fact({n})', flush=True)
            try:
                result = client.call(n)
            except TimeoutError:
                raise SystemExit(f'No reply for Fact({n}) after {rpc.TIMEOUT}s.') from None
            print(f'Got the response {result}')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
