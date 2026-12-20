if not __package__:
    # Direct scripts start in assignment-02, two levels below rabbitmq_config.py.
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from rabbitmq_config import connect_async

QUEUE_NAME = 'demo.city.alerts.02'
EXCHANGE_NAME = 'demo.city.alerts.fanout'
