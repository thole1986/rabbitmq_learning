import argparse
import random
from itertools import product

if not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rabbitmq_config import connect, connect_async

EXCHANGE_NAME = 'system_exchange'
EXCHANGE_DURABLE = True
BINDINGS = {
    'ErrorHandler': 'E.#',
    'WarningsFromC2': 'W.#.C2',
    'A3ActionTaker': '#.A3.#',
}
ROUTING_KEYS = [
    '.'.join(parts)
    for parts in product(('E', 'W', 'I'), ('H', 'M', 'L'), ('A1', 'A2', 'A3'), ('C1', 'C2', 'C3'))
]


def parse_messages() -> list[tuple[str, str]]:
    parser = argparse.ArgumentParser(description='Publish system events to a topic exchange.')
    parser.add_argument(
        'keys', nargs='*', metavar='KEY',
        help='Example: E.H.A3.C1 W.M.A1.C2. Defaults to 10 random events.',
    )
    keys = parser.parse_args().keys or random.choices(ROUTING_KEYS, k=10)
    for key in keys:
        if key not in ROUTING_KEYS:
            parser.error(f'Invalid key {key!r}. Use (E|W|I).(H|M|L).(A1|A2|A3).(C1|C2|C3).')
    return [(key, f'{key} ::::: <Message>') for key in keys]
