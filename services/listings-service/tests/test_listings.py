from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
from auth import get_current_user
from database import Base, get_db


# Simulated authenticated Keycloak user
def fake_current_user():
    return {
        "sub": "test-user-123",
        "name": "Test User",
        "preferred_username": "testuser",
        "email": "test@example.com",
    }


# Simulated second Keycloak user
def fake_other_user():
    return {
        "sub": "other-user-456",
        "name": "Other User",
        "preferred_username": "otheruser",
        "email": "other@example.com",
    }


@pytest.fixture
def client(monkeypatch):
    # Create a temporary in-memory test database
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestSession = sessionmaker(bind=test_engine)

    # Use SQLite instead of PostgreSQL during startup
    monkeypatch.setattr(main, "engine", test_engine)

    # Mock RabbitMQ so tests do not require a broker
    monkeypatch.setattr(
        main,
        "publish_listing_deleted",
        lambda listing_id: None,
    )

    def override_get_db():
        with TestSession() as db:
            yield db

    # Override database and authentication dependencies
    main.app.dependency_overrides[get_db] = override_get_db
    main.app.dependency_overrides[
        get_current_user
    ] = fake_current_user

    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
        test_engine.dispose()


def sample_listing():
    return {
        "title": "Studentcykel",
        "description": "Begagnad cykel i bra skick",
        "price": 1200,
        "location": "Luleå",
    }


# TEST 1: Getting listings from an empty database
def test_get_empty_listings(client):
    response = client.get("/api/listings")

    assert response.status_code == 200
    assert response.json() == []


# TEST 2: Creating a listing as an authenticated user
def test_create_listing(client):
    response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Studentcykel"
    assert response.json()["price"] == 1200
    assert response.json()["sellerId"] == "test-user-123"
    assert response.json()["sellerName"] == "Test User"
    assert "id" in response.json()

    # Seller email must not be exposed publicly (REQ20)
    assert "sellerEmail" not in response.json()


# TEST 3: Retrieving a specific listing
def test_get_listing(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    created = created_response.json()

    response = client.get(
        f"/api/listings/{created['id']}"
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Studentcykel"
    assert "sellerEmail" not in response.json()


# TEST 4: Updating an existing listing
def test_update_listing(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    created = created_response.json()

    updated_data = sample_listing()
    updated_data["price"] = 900

    response = client.put(
        f"/api/listings/{created['id']}",
        json=updated_data,
    )

    assert response.status_code == 200
    assert response.json()["price"] == 900
    assert "sellerEmail" not in response.json()


# TEST 5: Deleting a listing
def test_delete_listing(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    created = created_response.json()

    listing_id = created["id"]

    response = client.delete(
        f"/api/listings/{listing_id}"
    )

    assert response.status_code == 204

    # The deleted listing should no longer exist
    check = client.get(f"/api/listings/{listing_id}")
    assert check.status_code == 404


# TEST 6: Retrieving a listing that does not exist
def test_get_missing_listing(client):
    response = client.get("/api/listings/999")

    assert response.status_code == 404


# TEST 7: Updating a listing that does not exist
def test_update_missing_listing(client):
    response = client.put(
        "/api/listings/999",
        json=sample_listing(),
    )

    assert response.status_code == 404


# TEST 8: Deleting a listing that does not exist
def test_delete_missing_listing(client):
    response = client.delete("/api/listings/999")

    assert response.status_code == 404


# TEST 9: Rejecting an invalid price
def test_invalid_price(client):
    data = sample_listing()
    data["price"] = -100

    response = client.post(
        "/api/listings",
        json=data,
    )

    assert response.status_code == 422


# TEST 10: Rejecting an empty title
def test_empty_title(client):
    data = sample_listing()
    data["title"] = ""

    response = client.post(
        "/api/listings",
        json=data,
    )

    assert response.status_code == 422


# TEST 11: Reject listing creation without authentication
def test_create_listing_without_auth(client):
    # Remove the simulated authenticated user
    original = main.app.dependency_overrides.pop(
        get_current_user,
        None,
    )

    try:
        response = client.post(
            "/api/listings",
            json=sample_listing(),
        )

        assert response.status_code == 401
    finally:
        if original is not None:
            main.app.dependency_overrides[
                get_current_user
            ] = original


# TEST 12: Reject listing updates without authentication
def test_update_listing_without_auth(client):
    original = main.app.dependency_overrides.pop(
        get_current_user,
        None,
    )

    try:
        response = client.put(
            "/api/listings/1",
            json=sample_listing(),
        )

        assert response.status_code == 401
    finally:
        if original is not None:
            main.app.dependency_overrides[
                get_current_user
            ] = original


# TEST 13: Reject listing deletion without authentication
def test_delete_listing_without_auth(client):
    original = main.app.dependency_overrides.pop(
        get_current_user,
        None,
    )

    try:
        response = client.delete("/api/listings/1")

        assert response.status_code == 401
    finally:
        if original is not None:
            main.app.dependency_overrides[
                get_current_user
            ] = original


# TEST 14: Prevent another user from updating a listing
def test_update_listing_not_owner(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    listing_id = created_response.json()["id"]

    # Simulate another logged-in user
    main.app.dependency_overrides[
        get_current_user
    ] = fake_other_user

    try:
        updated_data = sample_listing()
        updated_data["price"] = 500

        response = client.put(
            f"/api/listings/{listing_id}",
            json=updated_data,
        )

        assert response.status_code == 403
    finally:
        main.app.dependency_overrides[
            get_current_user
        ] = fake_current_user

    # Confirm that the original listing was not changed
    check = client.get(f"/api/listings/{listing_id}")
    assert check.json()["price"] == 1200


# TEST 15: Prevent another user from deleting a listing
def test_delete_listing_not_owner(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    listing_id = created_response.json()["id"]

    # Simulate another logged-in user
    main.app.dependency_overrides[
        get_current_user
    ] = fake_other_user

    try:
        response = client.delete(
            f"/api/listings/{listing_id}"
        )

        assert response.status_code == 403
    finally:
        main.app.dependency_overrides[
            get_current_user
        ] = fake_current_user

    # Confirm that the listing still exists
    check = client.get(f"/api/listings/{listing_id}")
    assert check.status_code == 200


# TEST 16: Prevent users from assigning another seller ID
def test_cannot_spoof_seller_id(client):
    data = sample_listing()

    # Attempt to impersonate another seller
    data["sellerId"] = "another-user"
    data["sellerName"] = "Fake Seller"
    data["sellerEmail"] = "fake@example.com"

    response = client.post(
        "/api/listings",
        json=data,
    )

    assert response.status_code == 201

    # Seller information must come from the verified token
    assert response.json()["sellerId"] == "test-user-123"
    assert response.json()["sellerName"] == "Test User"
    assert "sellerEmail" not in response.json()

    # The stored email must come from the token
    contact = client.get(
        f"/api/listings/{response.json()['id']}/contact"
    )
    assert contact.status_code == 200
    assert contact.json()["sellerEmail"] == "test@example.com"


# TEST 17: Reject image uploads without authentication
def test_upload_image_without_auth(client):
    original = main.app.dependency_overrides.pop(
        get_current_user,
        None,
    )

    try:
        response = client.post(
            "/api/images",
            files={
                "file": (
                    "test.jpg",
                    b"not-a-real-image",
                    "image/jpeg",
                )
            },
        )

        assert response.status_code == 401
    finally:
        if original is not None:
            main.app.dependency_overrides[
                get_current_user
            ] = original


# ==========================================
# Seller Contact Tests (REQ20)
# ==========================================


# TEST: The public listing list must not expose seller email
def test_get_listings_hides_seller_email(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201

    response = client.get("/api/listings")

    assert response.status_code == 200
    assert len(response.json()) == 1

    for listing in response.json():
        assert "sellerEmail" not in listing


# TEST: Contact endpoint requires authentication
def test_get_contact_without_auth(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    listing_id = created_response.json()["id"]

    original = main.app.dependency_overrides.pop(
        get_current_user,
        None,
    )

    try:
        response = client.get(
            f"/api/listings/{listing_id}/contact"
        )

        assert response.status_code == 401
    finally:
        if original is not None:
            main.app.dependency_overrides[
                get_current_user
            ] = original


# TEST: A logged-in user can get the seller's contact info
def test_get_contact_authenticated(client):
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201
    listing_id = created_response.json()["id"]

    # Another logged-in user views the contact details
    main.app.dependency_overrides[
        get_current_user
    ] = fake_other_user

    try:
        response = client.get(
            f"/api/listings/{listing_id}/contact"
        )
    finally:
        main.app.dependency_overrides[
            get_current_user
        ] = fake_current_user

    assert response.status_code == 200
    assert response.json() == {
        "sellerName": "Test User",
        "sellerEmail": "test@example.com",
    }


# TEST: Contact endpoint returns 404 for a missing listing
def test_get_contact_missing_listing(client):
    response = client.get("/api/listings/999/contact")

    assert response.status_code == 404


# ==========================================
# RabbitMQ Event Tests
# ==========================================


# TEST 18: Publish listing.deleted when a listing is deleted
def test_delete_listing_publishes_event(
    client,
    monkeypatch,
):
    # Replace the RabbitMQ publisher with a mock
    publisher = Mock()

    monkeypatch.setattr(
        main,
        "publish_listing_deleted",
        publisher,
    )

    # Create a listing
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201

    listing_id = created_response.json()["id"]

    # Delete the listing
    response = client.delete(
        f"/api/listings/{listing_id}"
    )

    assert response.status_code == 204

    # Verify the event publisher was called once
    publisher.assert_called_once_with(listing_id)

    # Verify that the listing was deleted
    check = client.get(
        f"/api/listings/{listing_id}"
    )

    assert check.status_code == 404


# TEST 19: Unauthorized deletion must not publish an event
def test_unauthorized_delete_does_not_publish_event(
    client,
    monkeypatch,
):
    publisher = Mock()

    monkeypatch.setattr(
        main,
        "publish_listing_deleted",
        publisher,
    )

    # Create a listing as the original user
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201

    listing_id = created_response.json()["id"]

    # Switch to a different authenticated user
    main.app.dependency_overrides[
        get_current_user
    ] = fake_other_user

    try:
        response = client.delete(
            f"/api/listings/{listing_id}"
        )

        # A non-owner must not be allowed to delete
        assert response.status_code == 403

    finally:
        main.app.dependency_overrides[
            get_current_user
        ] = fake_current_user

    # No RabbitMQ event should be published
    publisher.assert_not_called()

    # The original listing must still exist
    check = client.get(
        f"/api/listings/{listing_id}"
    )

    assert check.status_code == 200


# TEST 20: Handle RabbitMQ publishing failure
def test_delete_listing_rabbitmq_failure(
    client,
    monkeypatch,
):
    # Simulate RabbitMQ being unavailable
    publisher = Mock(
        side_effect=ConnectionError(
            "RabbitMQ unavailable"
        )
    )

    monkeypatch.setattr(
        main,
        "publish_listing_deleted",
        publisher,
    )

    # Create a listing
    created_response = client.post(
        "/api/listings",
        json=sample_listing(),
    )

    assert created_response.status_code == 201

    listing_id = created_response.json()["id"]

    # Attempt to delete the listing
    response = client.delete(
        f"/api/listings/{listing_id}"
    )

    # Publishing failed, so the API returns 503
    assert response.status_code == 503

    # The publisher was called
    publisher.assert_called_once_with(listing_id)

    # The database deletion was already committed
    check = client.get(
        f"/api/listings/{listing_id}"
    )

    assert check.status_code == 404


# TEST 21: Missing listing must not publish an event
def test_missing_listing_does_not_publish_event(
    client,
    monkeypatch,
):
    publisher = Mock()

    monkeypatch.setattr(
        main,
        "publish_listing_deleted",
        publisher,
    )

    # Attempt to delete a listing that does not exist
    response = client.delete(
        "/api/listings/999"
    )

    assert response.status_code == 404

    # No event should be sent to RabbitMQ
    publisher.assert_not_called()
