import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock, patch

import pika
from yarl import URL

from rabbitmq_config import RabbitMQAdapter, connect, connect_async


class AdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, clear=True))
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.single = directory / '.env'
        self.cluster = directory / '.env.cluster'
        self.single.write_text(
            'RABBITMQ_DEFAULT_USER=single\nRABBITMQ_DEFAULT_PASS=local-pass\n'
        )
        self.cluster.write_text(
            'RABBITMQ_DEFAULT_USER=cluster\nRABBITMQ_DEFAULT_PASS=cluster-pass\n'
            'RABBIT10_AMQP_PORT=5681\nRABBIT2_AMQP_PORT=5673\n'
            'RABBIT1_AMQP_PORT=5672\nRABBIT1_UI_PORT=15672\n'
        )
        os.environ['RABBITMQ_ENV_FILE'] = str(self.cluster)

    def test_switch_profiles_in_one_process(self):
        cluster = RabbitMQAdapter.from_env()
        self.assertEqual(cluster.ports, (5672, 5673, 5681))
        self.assertNotIn('cluster-pass', repr(cluster))
        os.environ['RABBITMQ_ENV_FILE'] = str(self.single)
        single = RabbitMQAdapter.from_env()
        self.assertEqual(single.ports, (5672,))
        self.assertEqual(single.username, 'single')
        self.assertEqual(single.password, 'local-pass')

    def test_explicit_single_port_overrides_cluster(self):
        os.environ.update(RABBITMQ_PORT='5675', RABBITMQ_HOST='broker')
        adapter = RabbitMQAdapter.from_env()
        self.assertEqual((adapter.host, adapter.ports), ('broker', (5675,)))

    def test_bad_config_fails_before_connecting(self):
        with self.assertRaises(FileNotFoundError):
            RabbitMQAdapter.from_env(self.single.with_name('missing'))
        for value in ('', 'abc', '0', '65536'):
            with self.subTest(port=value), self.assertRaises(ValueError):
                os.environ['RABBITMQ_PORT'] = value
                RabbitMQAdapter.from_env()
        with self.assertRaises(ValueError):
            RabbitMQAdapter('demo', '')

    @patch('rabbitmq_config.pika.Connection')
    def test_sync_stops_at_first_available_node(self, open_connection):
        expected = object()
        open_connection.side_effect = [pika.exceptions.AMQPConnectionError(), expected]
        self.assertIs(connect(), expected)
        params = [call.args[0] for call in open_connection.call_args_list]
        self.assertEqual([p.port for p in params], [5672, 5673])
        self.assertEqual(params[-1].credentials.username, 'cluster')

    @patch('rabbitmq_config.pika.Connection')
    def test_sync_all_nodes_unavailable(self, open_connection):
        open_connection.side_effect = pika.exceptions.AMQPConnectionError()
        with self.assertRaises(pika.exceptions.AMQPConnectionError):
            connect()
        self.assertEqual(open_connection.call_count, 3)

    @patch('rabbitmq_config.pika.BlockingConnection')
    def test_blocking_connection_receives_all_nodes(self, open_connection):
        RabbitMQAdapter.from_env().connect_blocking()
        self.assertEqual([p.port for p in open_connection.call_args.args[0]],
                         [5672, 5673, 5681])

    @patch('rabbitmq_config.aio_pika.connect_robust', new_callable=AsyncMock)
    async def test_async_failover_and_recovery(self, open_connection):
        connection = Mock(url=URL('amqp://broker:5673/'))
        open_connection.side_effect = [ConnectionRefusedError(), connection]
        self.assertIs(await connect_async(), connection)
        self.assertEqual([c.kwargs['port'] for c in open_connection.await_args_list],
                         [5672, 5673])
        recover = connection.close_callbacks.add.call_args.args[0]
        for port in (5681, 5672, 5673):
            recover(connection, ConnectionResetError())
            self.assertEqual(connection.url.port, port)

    @patch('rabbitmq_config.aio_pika.connect_robust', new_callable=AsyncMock)
    async def test_async_all_nodes_unavailable(self, open_connection):
        open_connection.side_effect = ConnectionRefusedError()
        with self.assertRaises(ConnectionRefusedError):
            await connect_async()
        self.assertEqual(open_connection.await_count, 3)
