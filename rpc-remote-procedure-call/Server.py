import time

import pika

if __package__:
    from . import rpc_config as rpc
else:
    import rpc_config as rpc


def serve(channel):
    channel.queue_declare(queue=rpc.SERVER_QUEUE, durable=True)
    channel.basic_qos(prefetch_count=1)
    # Only one request can be waiting for its reply to be confirmed.
    pending_tag = None

    def on_request(ch, method, props, body):
        nonlocal pending_tag
        reply = rpc.make_reply(body, props.reply_to, props.correlation_id)
        if reply is None:
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
            return

        pending_tag = method.delivery_tag
        ch.basic_publish(
            exchange='', routing_key=props.reply_to, body=reply, mandatory=True,
            properties=pika.BasicProperties(correlation_id=props.correlation_id),
        )

    def on_return(ch, method, props, body):
        # Basic.Return precedes the confirm. Do not retry a vanished callback queue.
        print('[SKIP] Reply queue is gone.', flush=True)

    def on_confirm(frame):
        nonlocal pending_tag
        if isinstance(frame.method, pika.spec.Basic.Ack):
            channel.basic_ack(delivery_tag=pending_tag)
        else:
            channel.basic_nack(delivery_tag=pending_tag, requeue=True)
        pending_tag = None

    # Confirm and request callbacks share a worker. Never block it waiting for a confirm.
    channel.add_on_return_callback(on_return)
    channel.confirm_delivery(on_confirm)
    channel.basic_consume(queue=rpc.SERVER_QUEUE, on_message_callback=on_request)
    print(f'Awaiting RPC requests on {rpc.SERVER_QUEUE}', flush=True)
    while channel.is_open:
        time.sleep(0.5)


def main():
    with rpc.connect() as connection:
        serve(connection.channel())


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
