if __package__:
    from .routing import EXCHANGE_NAME, connect, parse_messages
else:
    from routing import EXCHANGE_NAME, connect, parse_messages


def main() -> None:
    messages = parse_messages()
    with connect() as connection:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='direct')

        for key, text in messages:
            channel.basic_publish(
                exchange=EXCHANGE_NAME, routing_key=key, body=text.encode('utf-8')
            )
            print(f'[Sent] {key}: {text}')


if __name__ == '__main__':
    main()
