if not __package__:
    from _bootstrap import setup_package

    __package__ = setup_package()

from rabbitmq_config import connect
from . import EXCHANGE_NAME, MESSAGES


def main() -> None:
    with connect() as connection:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='fanout')

        for message in MESSAGES:
            channel.basic_publish(
                exchange=EXCHANGE_NAME, routing_key='', body=message.encode()
            )
            print(f'[x] Sent {message}')


if __name__ == '__main__':
    main()
