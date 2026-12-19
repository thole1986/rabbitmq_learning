import time

from rabbitmq_config import connect


def callback(ch, method, properties, body):
    print(f" [x] Received {body}")


def main():
    with connect() as connection:
        channel = connection.channel()
        channel.queue_declare(queue='hello', durable=True)
        channel.basic_consume(queue='hello', on_message_callback=callback, auto_ack=True)

        print(' [*] Waiting for messages. To exit press CTRL+C')
        while channel.is_open:
            time.sleep(0.5)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Interrupted')
