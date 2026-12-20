if __package__:
    from . import routing
else:
    import routing


def main() -> None:
    messages = routing.parse_messages()
    with routing.connect() as connection:
        channel = connection.channel()
        channel.exchange_declare(
            exchange=routing.EXCHANGE_NAME, exchange_type='topic', durable=routing.EXCHANGE_DURABLE
        )
        for key, text in messages:
            channel.basic_publish(
                exchange=routing.EXCHANGE_NAME,
                routing_key=key,
                body=text.encode('utf-8'),
            )
            print(f'[Sent] {text}')


if __name__ == '__main__':
    main()
