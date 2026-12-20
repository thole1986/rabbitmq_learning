import time

if __package__:
    from . import routing
else:
    import routing


def consume(role: str) -> None:
    pattern = routing.BINDINGS[role]

    def on_message(channel, method, properties, body):
        print(f'[{role}] {body.decode("utf-8", errors="replace")}', flush=True)

    with routing.connect() as connection:
        channel = connection.channel()
        channel.exchange_declare(
            exchange=routing.EXCHANGE_NAME, exchange_type='topic', durable=routing.EXCHANGE_DURABLE
        )
        queue = channel.queue_declare(queue='', exclusive=True).method.queue
        channel.queue_bind(queue=queue, exchange=routing.EXCHANGE_NAME, routing_key=pattern)
        channel.basic_consume(queue=queue, on_message_callback=on_message, auto_ack=True)
        print(f'[{role}] Listening on {queue} for {pattern}', flush=True)

        # pika.Connection dispatches deliveries on a worker thread.
        while channel.is_open:
            time.sleep(0.5)


def run(role: str) -> None:
    try:
        consume(role)
    except KeyboardInterrupt:
        print('Stopped.')
