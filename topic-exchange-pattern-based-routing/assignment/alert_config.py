import aio_pika

if not __package__:
    # Direct scripts start two directories below rabbitmq_config.py.
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from rabbitmq_config import connect_async

QUEUE_NAME = 'demo.city.alerts.04'
EXCHANGE_NAME = 'demo.city.alerts.topic'
CATEGORIES = ('Alert', 'Suggestion', 'Complaint')
PRIORITIES = ('Low', 'Med', 'High')
OPERATORS = {
    'Operator-1': '*.High',
    'Operator-2': 'Alert.*',
    'Operator-3': 'Complaint.High',
    'Operator-4': '#',
}


def extract_routing_key(text: str) -> str | None:
    fields = text.split(':', 2)
    if len(fields) != 3:
        return None
    category, priority, content = (field.strip() for field in fields)
    if category not in CATEGORIES or priority not in PRIORITIES or not content:
        return None
    return f'{category}.{priority}'


async def declare_exchange(channel) -> aio_pika.abc.AbstractExchange:
    return await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)


async def bind_operator(channel, exchange, name: str) -> aio_pika.abc.AbstractQueue:
    queue = await channel.declare_queue(f'{EXCHANGE_NAME}.{name}', durable=True)
    await queue.bind(exchange, routing_key=OPERATORS[name])
    return queue
