import json
import os
from datetime import datetime, timezone
from uuid import uuid4

import pika

EXCHANGE = "unideal.events"
ROUTING_KEY = "listing.deleted"
PROFILE_QUEUE = "profile.listing-deleted"


def connection_parameters():
    username = os.environ["RABBITMQ_USER"]
    password = os.environ["RABBITMQ_PASSWORD"]

    return pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "localhost"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=pika.PlainCredentials(username, password),
        heartbeat=30,
        socket_timeout=5,
        blocked_connection_timeout=10,
        connection_attempts=2,
        retry_delay=1,
    )


def publish_listing_deleted(listing_id: int) -> str:
    if type(listing_id) is not int or listing_id <= 0:
        raise ValueError(
            "listing_id must be a positive integer"
        )

    event_id = str(uuid4())

    event = {
        "event_id": event_id,
        "type": ROUTING_KEY,
        "version": 1,
        "listing_id": listing_id,
        "occurred_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    connection = pika.BlockingConnection(
        connection_parameters()
    )

    try:
        channel = connection.channel()

        channel.exchange_declare(
            exchange=EXCHANGE,
            exchange_type="topic",
            durable=True,
        )

        channel.queue_declare(
            queue=PROFILE_QUEUE,
            durable=True,
        )

        channel.queue_bind(
            queue=PROFILE_QUEUE,
            exchange=EXCHANGE,
            routing_key=ROUTING_KEY,
        )

        channel.confirm_delivery()

        delivered = channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=ROUTING_KEY,
            body=json.dumps(event).encode("utf-8"),
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json",
                message_id=event_id,
                type=ROUTING_KEY,
            ),
            mandatory=True,
        )

        if delivered is False:
            raise RuntimeError(
                "RabbitMQ did not confirm the event"
            )

    finally:
        if connection.is_open:
            connection.close()

    return event_id
