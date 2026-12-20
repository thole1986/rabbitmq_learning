import aio_pika

if not __package__:
    # Direct scripts start two directories below rabbitmq_config.py.
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from rabbitmq_config import connect_async

QUEUE_NAME = 'demo.city.alerts.03'
EXCHANGE_NAME = 'demo.city.alerts.direct'
OPERATORS = {
    'Operator-1': 'Alert',
    'Operator-2': 'Suggestion',
    'Operator-3': 'Complaint',
}


def extract_category(text: str) -> str | None:
    prefix, separator, content = text.partition(':')
    category = prefix.strip()
    if separator and content.strip() and category in OPERATORS.values():
        return category
    return None


async def bind_category(channel, exchange, category: str) -> aio_pika.abc.AbstractQueue:
    queue = await channel.declare_queue(f'{EXCHANGE_NAME}.{category}', durable=True)
    await queue.bind(exchange, routing_key=category)
    return queue
