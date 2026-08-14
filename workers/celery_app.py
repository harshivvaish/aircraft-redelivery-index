import os
from celery import Celery

app = Celery(
    'redelivery_workers',
    broker='amqp://guest:guest@localhost:5672//',
    backend='rpc://'
)

app.conf.update(
    worker_concurrency=4,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    broker_connection_retry=True,
    broker_connection_retry_on_startup=True,
    worker_name=os.environ.get('CELERY_WORKER_NAME', 'redelivery-worker'),
    # The comma inside the parentheses is REQUIRED for Celery to read this properly
    imports=('workers.vision_worker',)
)