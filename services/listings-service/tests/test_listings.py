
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

    def override_get_db():
        with TestSession() as db:
            yield db

    # Override database and authentication dependencies
    main.app.dependency_overrides[get_db] = override_get_db
    main.app.dependency_overrides[get_current_user] = fake_current_user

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
            main.app.dependency_overrides[get_current_user] = original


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
            main.app.dependency_overrides[get_current_user] = original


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
            main.app.dependency_overrides[get_current_user] = original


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
    assert response.json()["sellerEmail"] == "test@example.com"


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
            main.app.dependency_overrides[get_current_user] = original
