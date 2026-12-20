import time

if not __package__:
    from _bootstrap import setup_package

    __package__ = setup_package()

from rabbitmq_config import connect
from . import EXCHANGE_NAME


def callback(ch, method, properties, body) -> None:
    print(f'[x] Received {body.decode(errors="replace")}', flush=True)


def main() -> None:
    with connect() as connection:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='fanout')

        # Each subscriber needs its own queue to receive every broadcast.
        result = channel.queue_declare(queue='', exclusive=True)
        queue_name = result.method.queue
        channel.queue_bind(queue=queue_name, exchange=EXCHANGE_NAME, routing_key='')
        channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)
        print(f'[*] Listening on {queue_name}. Press Ctrl+C to stop.', flush=True)

        # pika.Connection dispatches callbacks on a worker thread.
        while channel.is_open:
            time.sleep(0.5)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
