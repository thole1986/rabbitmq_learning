import argparse
import random

if not __package__:
    # Direct scripts start one directory below rabbitmq_config.py.
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rabbitmq_config import connect, connect_async

EXCHANGE_NAME = 'logs_exchange'
MESSAGES = {'Error': 'EMsg', 'Warning': 'WMsg', 'Info': 'IMsg', 'Other': 'OMsg'}
BINDINGS = {
    'Alarm': ('Error', 'Warning'),
    'FileWriter': ('Warning',),
    'Screen': ('Error', 'Warning', 'Info'),
}


def parse_messages() -> list[tuple[str, str]]:
    parser = argparse.ArgumentParser(description='Publish logs to a direct exchange.')
    parser.add_argument(
        'keys', nargs='*', metavar='KEY',
        help='Error, Warning, Info or Other. Defaults to 10 random messages.',
    )
    keys = parser.parse_args().keys or random.choices(list(MESSAGES), k=10)
    for key in keys:
        if key not in MESSAGES:
            parser.error(f'Unknown key {key!r}. Choose from {", ".join(MESSAGES)}.')
    return [(key, MESSAGES[key]) for key in keys]
