import argparse
from math import factorial

if not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rabbitmq_config import connect, connect_async

SERVER_QUEUE = 'rpc_server_queue'
TIMEOUT = 5  # seconds
MAX_N = 1000  # Keep decimal replies small enough for Python's int/string conversion.
INVALID_NUMBER = f'Expected an integer from 0 to {MAX_N}.'


def parse_numbers() -> list[int]:
    parser = argparse.ArgumentParser(description='Request factorials over RabbitMQ.')
    parser.add_argument('numbers', nargs='*', type=int, metavar='N', help='Defaults to 5.')
    numbers = parser.parse_args().numbers or [5]
    if any(not 0 <= n <= MAX_N for n in numbers):
        parser.error(INVALID_NUMBER)
    return numbers


def fact(n: int) -> int:
    if not 0 <= n <= MAX_N:
        raise ValueError(INVALID_NUMBER)
    return factorial(n)


def make_reply(body: bytes, reply_to: str | None, correlation_id: str | None) -> bytes | None:
    if not reply_to or reply_to == SERVER_QUEUE or not correlation_id:
        print('[SKIP] Invalid reply_to or missing correlation_id.', flush=True)
        return None
    try:
        n = int(body)
        result = fact(n)
    except ValueError:
        print('[ERROR]', INVALID_NUMBER, flush=True)
        return f'ERROR: {INVALID_NUMBER}'.encode()
    print(f'called fact({n})', flush=True)
    return str(result).encode()


def read_reply(body: bytes) -> int:
    if body.startswith(b'ERROR: '):
        raise ValueError(body.decode())
    return int(body)
