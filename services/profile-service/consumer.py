import json
import logging
import os
import time

import pika
from sqlalchemy import delete

from database import SessionLocal
from models import Favorite


EXCHANGE = "unideal.events"
ROUTING_KEY = "listing.deleted"
QUEUE = "profile.listing-deleted"

logger = logging.getLogger(__name__)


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


def handle_event(
    body: bytes,
    session_factory=SessionLocal,
) -> int:
    try:
        event = json.loads(body)
    except (
        ValueError,
        UnicodeDecodeError,
        TypeError,
    ) as exc:
        raise ValueError(
            "Invalid JSON event"
        ) from exc

    if not isinstance(event, dict):
        raise ValueError(
            "Event must be an object"
        )

    if (
        event.get("type") != ROUTING_KEY
        or event.get("version") != 1
    ):
        raise ValueError(
            "Unexpected event type or version"
        )

    listing_id = event.get("listing_id")

    if type(listing_id) is not int or listing_id <= 0:
        raise ValueError(
            "listing_id must be a positive integer"
        )

    with session_factory() as session:
        result = session.execute(
            delete(Favorite).where(
                Favorite.listing_id == listing_id
            )
        )

        session.commit()

        return result.rowcount


def consume_forever():
    while True:
        connection = None

        try:
            connection = pika.BlockingConnection(
                connection_parameters()
            )

            channel = connection.channel()

            channel.exchange_declare(
                exchange=EXCHANGE,
                exchange_type="topic",
                durable=True,
            )

            channel.queue_declare(
                queue=QUEUE,
                durable=True,
            )

            channel.queue_bind(
                queue=QUEUE,
                exchange=EXCHANGE,
                routing_key=ROUTING_KEY,
            )

            channel.basic_qos(
                prefetch_count=1
            )

            def on_message(
                ch,
                method,
                properties,
                body,
            ):
                try:
                    removed = handle_event(body)

                except ValueError:
                    logger.exception(
                        "Invalid listing.deleted message"
                    )

                    ch.basic_reject(
                        delivery_tag=method.delivery_tag,
                        requeue=False,
                    )

                except Exception:
                    logger.exception(
                        "Error handling listing.deleted"
                    )

                    ch.basic_nack(
                        delivery_tag=method.delivery_tag,
                        requeue=True,
                    )

                    ch.stop_consuming()

                else:
                    ch.basic_ack(
                        delivery_tag=method.delivery_tag
                    )

                    logger.info(
                        "Removed %d favorites",
                        removed,
                    )

            channel.basic_consume(
                queue=QUEUE,
                on_message_callback=on_message,
                auto_ack=False,
            )

            logger.info(
                "Listening to %s on queue %s",
                ROUTING_KEY,
                QUEUE,
            )

            channel.start_consuming()

        except Exception:
            logger.exception(
                "Profile worker disconnected"
            )

        finally:
            if (
                connection is not None
                and connection.is_open
            ):
                connection.close()

        time.sleep(5)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO
    )

    consume_forever()
