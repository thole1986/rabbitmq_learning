import argparse
import asyncio
import random

import aio_pika

if __package__:
    from .alert_config import QUEUE_NAME, connect_async, extract_category
else:
    from alert_config import QUEUE_NAME, connect_async, extract_category


SAMPLES = (
    'Alert: There is a fire near the central market.',
    'Alert: The underpass is flooded.',
    'Alert: A tree has fallen across the main road.',
    'Suggestion: Improve the street lights near the park.',
    'Suggestion: Add a bus stop near the library.',
    'Suggestion: Build a bike lane along the river.',
    'Complaint: The electricity is out on Oak Street.',
    'Complaint: The rubbish bins on Pine Street are full.',
    'Complaint: The water supply has stopped on Lake Road.',
)


async def send_messages(messages: list[str]) -> None:
    async with await connect_async() as connection:
        channel = await connection.channel()
        await channel.declare_queue(QUEUE_NAME, durable=True)
        for text in messages:
            message = aio_pika.Message(
                body=text.encode('utf-8'),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            # The citizen always sends to the central inbox.
            await channel.default_exchange.publish(message, routing_key=QUEUE_NAME)
            print('[SENT]', text, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Send a city report or shuffle all samples.')
    parser.add_argument('message', nargs='?', help='Example: "Alert: The road is flooded."')
    args = parser.parse_args()
    if args.message is None:
        messages = list(SAMPLES)
        random.shuffle(messages)
    elif extract_category(args.message) is None:
        parser.error('Use Alert:, Suggestion: or Complaint: followed by a non-empty message.')
    else:
        messages = [args.message]
    asyncio.run(send_messages(messages))
