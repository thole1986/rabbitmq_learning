import os
from pathlib import Path

import aio_pika
import pika
from dotenv import load_dotenv


def _credentials() -> tuple[str, str]:
    load_dotenv(Path(__file__).with_name('.env'))
    username = os.getenv('RABBITMQ_DEFAULT_USER')
    password = os.getenv('RABBITMQ_DEFAULT_PASS')
    if not username or not password:
        raise ValueError('Set RABBITMQ_DEFAULT_USER and RABBITMQ_DEFAULT_PASS in .env')

    return username, password


async def connect_async() -> aio_pika.abc.AbstractRobustConnection:
    username, password = _credentials()
    return await aio_pika.connect_robust(
        host='localhost',
        login=username,
        password=password,
    )


def connect():
    username, password = _credentials()
    return pika.Connection(pika.ConnectionParameters(
        host='localhost',
        credentials=pika.PlainCredentials(username, password),
    ))
