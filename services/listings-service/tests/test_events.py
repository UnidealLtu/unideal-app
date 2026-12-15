
from unittest.mock import Mock

import main
from test_listings import client, sample_listing


def test_delete_publishes_event(
    client, monkeypatch
):
    publisher = Mock()

    monkeypatch.setattr(
        main,
        "publish_listing_deleted",
        publisher,
    )

    created = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    listing_id = created.json()["id"]

    response = client.delete(
        f"/api/listings/{listing_id}"
    )

    assert response.status_code == 204

    publisher.assert_called_once_with(
        listing_id
    )
