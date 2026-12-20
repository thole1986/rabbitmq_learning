import asyncio
import importlib
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pika

client = importlib.import_module('rpc-remote-procedure-call.Client')
server = importlib.import_module('rpc-remote-procedure-call.Server')
async_client = importlib.import_module('rpc-remote-procedure-call.async_Client')
rpc = client.rpc


class FactorialTests(unittest.TestCase):
    def test_factorial(self):
        self.assertEqual([rpc.fact(n) for n in (0, 1, 5, 10)], [1, 1, 120, 3628800])

    @patch('builtins.print')
    def test_invalid_request(self, _print):
        for body in (b'-1', b'1.5', b'1001', b''):
            reply = rpc.make_reply(body, 'callback', 'id')
            with self.assertRaisesRegex(ValueError, 'Expected an integer'):
                rpc.read_reply(reply)
        self.assertIsNone(rpc.make_reply(b'5', None, 'id'))
        self.assertIsNone(rpc.make_reply(b'5', 'callback', None))
        self.assertIsNone(rpc.make_reply(b'5', rpc.SERVER_QUEUE, 'id'))

    @patch('builtins.print')
    def test_request_ack_waits_for_reply_confirm(self, _print):
        channel = Mock(is_open=False)
        server.serve(channel)
        on_request = channel.basic_consume.call_args.kwargs['on_message_callback']
        on_confirm = channel.confirm_delivery.call_args.args[0]
        props = pika.BasicProperties(reply_to='callback', correlation_id='id')
        on_request(channel, Mock(delivery_tag=7), props, b'5')
        reply = channel.basic_publish.call_args.kwargs
        self.assertEqual(reply['routing_key'], 'callback')
        self.assertEqual(reply['properties'].correlation_id, 'id')
        self.assertEqual(reply['body'], b'120')
        channel.basic_ack.assert_not_called()
        on_confirm(Mock(method=pika.spec.Basic.Ack()))
        channel.basic_ack.assert_called_once_with(delivery_tag=7)

        on_request(channel, Mock(delivery_tag=8), props, b'6')
        on_confirm(Mock(method=pika.spec.Basic.Nack()))
        channel.basic_nack.assert_called_once_with(delivery_tag=8, requeue=True)

    @patch.object(rpc, 'connect')
    def test_late_reply_cannot_complete_next_call(self, connect):
        channel = connect.return_value.channel.return_value
        caller = client.FactRPCClient()
        with patch.object(rpc, 'TIMEOUT', 0), self.assertRaises(TimeoutError):
            caller.call(5)
        self.assertFalse(caller.pending)
        late = channel.basic_publish.call_args.kwargs['properties']

        def respond(**kwargs):
            caller.on_response(channel, Mock(delivery_tag=1), late, b'120')
            caller.on_response(channel, Mock(delivery_tag=2), kwargs['properties'], b'720')

        channel.basic_publish.side_effect = respond
        self.assertEqual(caller.call(6), 720)
        self.assertEqual(channel.basic_ack.call_count, 2)
        self.assertFalse(caller.pending)


class AsyncClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_reordered_and_duplicate_replies(self):
        channel = Mock()
        caller = async_client.FactRPCClient(channel, 'callback')
        requests = {}

        async def publish(message, routing_key):
            self.assertEqual(routing_key, rpc.SERVER_QUEUE)
            requests[message.body] = message.correlation_id
            if len(requests) == 2:
                for n, result in [(b'6', b'720'), (b'6', b'999'), (b'5', b'120')]:
                    reply = MagicMock(correlation_id=requests[n], body=result)
                    await caller.on_response(reply)
                    reply.process.return_value.__aexit__.assert_awaited_once()

        channel.default_exchange.publish = publish
        results = await asyncio.gather(caller.call(5), caller.call(6))
        self.assertEqual(results, [120, 720])
        self.assertFalse(caller.pending)

    async def test_failed_publish_clears_pending(self):
        channel = Mock()
        channel.default_exchange.publish = AsyncMock(side_effect=ConnectionError)
        caller = async_client.FactRPCClient(channel, 'callback')
        with self.assertRaises(ConnectionError):
            await caller.call(5)
        self.assertFalse(caller.pending)
