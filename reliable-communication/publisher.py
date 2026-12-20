from queue import Empty, Queue

import pika

if __package__:
    from . import reliable as lab
else:
    import reliable as lab


def main():
    keys = lab.parse_keys()
    with lab.connect() as connection:
        channel = connection.channel()
        lab.declare(channel)
        # One outstanding publish. Basic.Return precedes its confirm if unroutable.
        results = Queue()
        channel.add_on_return_callback(lambda *_: results.put('unroutable'))
        channel.confirm_delivery(lambda frame: results.put(frame.method))
        for key in keys:
            body = lab.MESSAGES[key]
            channel.basic_publish(
                exchange=lab.EXCHANGE, routing_key=key, body=body.encode(),
                properties=pika.BasicProperties(delivery_mode=2), mandatory=True,
            )
            try:
                result = results.get(timeout=10)
            except Empty:
                raise TimeoutError(f'{key} delivery status unknown') from None
            if not isinstance(result, pika.spec.Basic.Ack):
                raise RuntimeError(f'{key} failed: {result}')
            print(f'[CONFIRMED] {key} {body}', flush=True)


if __name__ == '__main__':
    main()
