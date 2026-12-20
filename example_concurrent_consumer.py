
import asyncio
import json

import aio_pika
from aio_pika import Message, DeliveryMode
from aio_pika.exceptions import DeliveryError


async def publish_event(
    exchange,
    routing_key: str,
    event: dict,
):
    event_id = event["event_id"]

    body = json.dumps(event).encode()

    message = Message(
        body=body,
        message_id=event_id,
        content_type="application/json",
        delivery_mode=DeliveryMode.PERSISTENT,
    )

    try:
        confirmation = await exchange.publish(
            message,
            routing_key=routing_key,
            mandatory=True,
            timeout=5.0,
        )

        print(
            f"Published successfully: {event_id}, "
            f"confirmation={confirmation}"
        )

        return True

    except DeliveryError as exc:
        print(f"Delivery rejected: {event_id}: {exc}")
        return False

    except TimeoutError:
        print(f"Publish status uncertain: {event_id}")
        return False

    except Exception as exc:
        print(f"Publish error: {event_id}: {exc}")
        return False


async def main():
    connection = await aio_pika.connect_robust(
        "amqp://guest:guest@localhost/"
    )

    async with connection:
        channel = await connection.channel(
            publisher_confirms=True,
            on_return_raises=True,
        )

        queue = await channel.declare_queue(
            "orders",
            durable=True,
        )

        events = [
            {
                "event_id": f"evt_{i}",
                "event_type": "order.created",
                "order_id": i,
            }
            for i in range(1, 101)
        ]

        # Giới hạn số lượng publish đồng thời
        semaphore = asyncio.Semaphore(20)

        async def bounded_publish(event):
            async with semaphore:
                return await publish_event(
                    channel.default_exchange,
                    queue.name,
                    event,
                )

        results = await asyncio.gather(
            *(bounded_publish(event) for event in events)
        )

        print(f"Success: {results.count(True)}")
        print(f"Failed/uncertain: {results.count(False)}")


if __name__ == "__main__":
    asyncio.run(main())
