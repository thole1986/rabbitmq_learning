import random
import time

if __package__:
    from . import reliable as lab
else:
    import reliable as lab


def process(channel, method, properties, body):
    text = body.decode()
    print(f'[WORK] {method.routing_key} {text} redelivered={method.redelivered}', flush=True)
    time.sleep(lab.WORK_SECONDS)
    channel.basic_ack(delivery_tag=method.delivery_tag)
    print(f'[ACK] {text}', flush=True)


def main():
    with lab.connect() as connection:
        channel = connection.channel()
        lab.declare(channel)
        channel.basic_qos(prefetch_count=1)
        channel.basic_consume(queue=lab.QUEUE, on_message_callback=process, auto_ack=False)
        print(f'[*] Listening as subscriber {random.randint(1, 100)}', flush=True)
        while channel.is_open:
            time.sleep(0.5)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
