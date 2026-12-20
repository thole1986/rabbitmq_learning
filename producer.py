from rabbitmq_config import connect


def main():
    with connect() as connection:
        channel = connection.channel()
        channel.queue_declare(queue='hello', durable=True)
        channel.basic_publish(exchange='', routing_key='hello', body=b'Hello World!')
        print(" [x] Sent 'Hello World!'")


if __name__ == '__main__':
    main()
