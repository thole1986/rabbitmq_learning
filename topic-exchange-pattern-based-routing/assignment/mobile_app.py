import argparse
import asyncio
import random

import aio_pika

if __package__:
    from .alert_config import QUEUE_NAME, connect_async, extract_routing_key
else:
    from alert_config import QUEUE_NAME, connect_async, extract_routing_key


SAMPLES = (
    'Alert: High: There is a fire near the central market.',
    'Alert: Med: The underpass is flooded.',
    'Alert: Low: A branch is blocking the bike lane.',
    'Suggestion: Low: Improve the street lights near the park.',
    'Suggestion: Med: Add a bus stop near the library.',
    'Suggestion: High: Open an emergency shelter before the storm.',
    'Complaint: High: The electricity is out on Oak Street.',
    'Complaint: Low: The rubbish bins on Pine Street are full.',
    'Complaint: Med: The water supply has stopped on Lake Road.',
)


async def send_messages(messages: list[str]) -> None:
    async with await connect_async() as connection:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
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
    parser.add_argument('message', nargs='?', help='Example: "Alert: High: The road is flooded."')
    args = parser.parse_args()
    if args.message is None:
        messages = list(SAMPLES)
        random.shuffle(messages)
    elif extract_routing_key(args.message) is None:
        parser.error('Expected (Alert|Suggestion|Complaint): (Low|Med|High): non-empty message.')
    else:
        messages = [args.message]
    asyncio.run(send_messages(messages))
