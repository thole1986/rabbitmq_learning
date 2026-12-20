import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import aio_pika
import pika
from dotenv import dotenv_values
from pika.adapters.utils.connection_workflow import AMQPConnectionWorkflowFailed


@dataclass(frozen=True)
class RabbitMQAdapter:
    """Open connections to one local broker or several published AMQP ports."""

    username: str
    password: str = field(repr=False)
    host: str = '127.0.0.1'
    ports: tuple[int, ...] = (5672,)

    def __post_init__(self) -> None:
        if not self.username or not self.password:
            raise ValueError('Set RABBITMQ_DEFAULT_USER and RABBITMQ_DEFAULT_PASS')
        if not self.host or not self.ports or any(
            not 1 <= port <= 65535 for port in self.ports
        ):
            raise ValueError('Expected a RabbitMQ host and AMQP ports in 1..65535')
        if len(set(self.ports)) != len(self.ports):
            raise ValueError('RabbitMQ ports must be distinct')

    @classmethod
    def from_env(cls, env_file: str | Path | None = None) -> 'RabbitMQAdapter':
        selected = env_file or os.getenv('RABBITMQ_ENV_FILE')
        path = Path(selected) if selected else Path(__file__).with_name('.env')
        if selected and not path.is_file():
            raise FileNotFoundError(f'RabbitMQ env file not found: {path}')

        # Read a fresh profile without leaving old credentials in os.environ.
        config = {**dotenv_values(path), **os.environ}
        nodes = {}
        for key in config:
            match = re.fullmatch(r'RABBIT([1-9]\d*)_AMQP_PORT', key)
            if match:
                nodes[int(match.group(1))] = key

        if 'RABBITMQ_PORT' in config or not nodes:
            keys = ['RABBITMQ_PORT']
        else:
            keys = [nodes[index] for index in sorted(nodes)]

        ports = []
        for key in keys:
            try:
                port = int(config.get(key, '5672') or '')
            except ValueError:
                raise ValueError(f'{key} must be an AMQP port number') from None
            ports.append(port)

        return cls(
            username=config.get('RABBITMQ_DEFAULT_USER') or '',
            password=config.get('RABBITMQ_DEFAULT_PASS') or '',
            host=config.get('RABBITMQ_HOST', '127.0.0.1') or '',
            ports=tuple(ports),
        )

    def _parameters(self, port: int) -> pika.ConnectionParameters:
        return pika.ConnectionParameters(
            host=self.host,
            port=port,
            credentials=pika.PlainCredentials(self.username, self.password),
            socket_timeout=3,
            stack_timeout=5,
        )

    def connect(self) -> pika.Connection:
        last_error: Exception
        for port in self.ports:
            try:
                return pika.Connection(self._parameters(port))
            except (
                pika.exceptions.ProbableAuthenticationError,
                pika.exceptions.ProbableAccessDeniedError,
            ):
                raise
            except (
                pika.exceptions.AMQPConnectionError,
                AMQPConnectionWorkflowFailed,
                OSError,
            ) as exc:
                last_error = exc
        raise last_error

    def connect_blocking(self) -> pika.BlockingConnection:
        """For scripts that use channel.start_consuming()."""
        return pika.BlockingConnection([self._parameters(port) for port in self.ports])

    async def connect_async(self) -> aio_pika.abc.AbstractRobustConnection:
        last_error: OSError
        for port in self.ports:
            try:
                connection = await aio_pika.connect_robust(
                    host=self.host,
                    port=port,
                    login=self.username,
                    password=self.password,
                    timeout=5,
                    fail_fast=True,
                )
            except (
                aio_pika.exceptions.AuthenticationError,
                aio_pika.exceptions.ProbableAuthenticationError,
            ):
                raise
            except OSError as exc:
                last_error = exc
                continue

            if len(self.ports) > 1:
                connection.close_callbacks.add(self._next_port)
            return connection
        raise last_error

    def _next_port(self, connection: aio_pika.RobustConnection, _error) -> None:
        # aio-pika reads connection.url again on each transport recovery.
        index = self.ports.index(connection.url.port)
        connection.url = connection.url.with_port(self.ports[(index + 1) % len(self.ports)])


def connect() -> pika.Connection:
    return RabbitMQAdapter.from_env().connect()


async def connect_async() -> aio_pika.abc.AbstractRobustConnection:
    return await RabbitMQAdapter.from_env().connect_async()
