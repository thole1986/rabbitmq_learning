import time

if __package__:
    from .routing import BINDINGS, EXCHANGE_NAME, connect
else:
    from routing import BINDINGS, EXCHANGE_NAME, connect


def consume(role: str) -> None:
    keys = BINDINGS[role]

    def on_message(channel, method, properties, body):
        text = body.decode('utf-8', errors='replace')
        print(f'[{role}] {method.routing_key}: {text}', flush=True)

    with connect() as connection:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='direct')
        queue_name = channel.queue_declare(queue='', exclusive=True).method.queue
        for key in keys:
            channel.queue_bind(queue=queue_name, exchange=EXCHANGE_NAME, routing_key=key)

        channel.basic_consume(queue=queue_name, on_message_callback=on_message, auto_ack=True)
        print(f'[{role}] Listening on {queue_name} for {", ".join(keys)}', flush=True)

        # pika.Connection dispatches deliveries on a worker thread.
        while channel.is_open:
            time.sleep(0.5)


def run(role: str) -> None:
    try:
        consume(role)
    except KeyboardInterrupt:
        print('Stopped.')
