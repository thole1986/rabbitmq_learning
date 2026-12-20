import importlib
import unittest
from unittest.mock import AsyncMock, Mock, patch

import pika

publisher = importlib.import_module('reliable-communication.publisher')
subscriber = importlib.import_module('reliable-communication.subscriber')
async_publisher = importlib.import_module('reliable-communication.async_publisher')
lab = publisher.lab


class ReliableTests(unittest.IsolatedAsyncioTestCase):
    def test_keys(self):
        with patch('sys.argv', ['publisher.py']):
            keys = lab.parse_keys()
            self.assertEqual(len(keys), 10)
            self.assertTrue(set(keys) <= lab.MESSAGES.keys())
        with patch('sys.argv', ['publisher.py', 'Info', 'Error', 'Info']):
            self.assertEqual(lab.parse_keys(), ['Info', 'Error', 'Info'])

    @patch.object(lab, 'connect')
    def test_returned_message_is_not_confirmed(self, connect):
        channel = connect.return_value.__enter__.return_value.channel.return_value

        def return_then_ack(**kwargs):
            channel.add_on_return_callback.call_args.args[0]()
            channel.confirm_delivery.call_args.args[0](Mock(method=pika.spec.Basic.Ack()))

        channel.basic_publish.side_effect = return_then_ack
        with patch('sys.argv', ['publisher.py', 'Warning']):
            with self.assertRaisesRegex(RuntimeError, 'unroutable'):
                publisher.main()
        publish = channel.basic_publish.call_args.kwargs
        self.assertTrue(publish['mandatory'])
        self.assertEqual(publish['properties'].delivery_mode, 2)

    @patch('builtins.print')
    def test_interrupted_work_is_not_acked(self, _print):
        channel = Mock()
        with patch.object(subscriber.time, 'sleep', side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                subscriber.process(channel, Mock(), None, b'EMsg')
        channel.basic_ack.assert_not_called()

    @patch.object(lab, 'connect_async')
    async def test_async_publisher_propagates_failed_confirm(self, connect):
        channel = AsyncMock()
        connection = connect.return_value.__aenter__.return_value
        connection.channel = AsyncMock(return_value=channel)
        exchange = channel.declare_exchange.return_value
        exchange.publish.side_effect = TimeoutError
        with patch('sys.argv', ['async_publisher.py', 'Info']):
            with self.assertRaises(TimeoutError):
                await async_publisher.main()
        self.assertEqual(channel.declare_queue.return_value.bind.await_count, 4)
        self.assertEqual(exchange.publish.await_args.args[0].body, b'IMsg')
