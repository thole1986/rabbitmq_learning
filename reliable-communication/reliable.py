import argparse
import random
import sys
from pathlib import Path

import aio_pika

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rabbitmq_config import connect, connect_async

EXCHANGE = 'reliable.logs'
QUEUE = 'reliable.tasks'
MESSAGES = {'Error': 'EMsg', 'Warning': 'WMsg', 'Info': 'IMsg', 'Other': 'OMsg'}
WORK_SECONDS = 5


def parse_keys() -> list[str]:
    parser = argparse.ArgumentParser(description='Publish reliable log messages.')
    parser.add_argument('keys', nargs='*', metavar='KEY', help=', '.join(MESSAGES))
    keys = parser.parse_args().keys
    for key in keys:
        if key not in MESSAGES:
            parser.error(f'Unknown key {key!r}. Choose from {", ".join(MESSAGES)}.')
    return keys or random.choices(list(MESSAGES), k=10)


def declare(channel):
    channel.exchange_declare(exchange=EXCHANGE, exchange_type='direct', durable=True)
    channel.queue_declare(queue=QUEUE, durable=True)
    for key in MESSAGES:
        channel.queue_bind(exchange=EXCHANGE, queue=QUEUE, routing_key=key)


async def declare_async(channel):
    exchange = await channel.declare_exchange(EXCHANGE, aio_pika.ExchangeType.DIRECT, durable=True)
    queue = await channel.declare_queue(QUEUE, durable=True)
    for key in MESSAGES:
        await queue.bind(exchange, routing_key=key)
    return exchange, queue
