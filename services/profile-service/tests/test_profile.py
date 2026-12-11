import os
import time
from types import SimpleNamespace

# Use an in-memory SQLite database during tests, so no PostgreSQL is needed.
# Must be set before database.py is imported.
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import auth
import main
from auth import get_current_user
from database import get_db


# Simulated logged-in Keycloak user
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
    # Temporary in-memory database that is created for each test
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSession = sessionmaker(bind=test_engine)

    # Create the tables in the test database at startup
    monkeypatch.setattr(main, "engine", test_engine)

    def override_get_db():
        with TestSession() as db:
            yield db

    # Replace the database and the logged-in user
    main.app.dependency_overrides[get_db] = override_get_db
    main.app.dependency_overrides[get_current_user] = fake_current_user

    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
        test_engine.dispose()


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------

# A new user without a saved profile gets name and email from Keycloak
def test_get_profile_for_new_user(client):
    response = client.get("/api/profile/me")

    assert response.status_code == 200
    assert response.json() == {
        "id": "test-user-123",
        "name": "Test User",
        "email": "test@example.com",
    }


# Updating the name saves it and returns the new profile
def test_update_profile_name(client):
    response = client.put("/api/profile/me", json={"name": "Hanna"})

    assert response.status_code == 200
    assert response.json()["name"] == "Hanna"

    # The new name is stored and returned on the next request
    response = client.get("/api/profile/me")
    assert response.json()["name"] == "Hanna"


# Sending an empty update changes nothing
def test_update_profile_without_changes(client):
    response = client.put("/api/profile/me", json={})

    assert response.status_code == 200
    assert response.json()["name"] == "Test User"


# A user without a name in Keycloak falls back to the username
def test_profile_name_falls_back_to_username(client):
    main.app.dependency_overrides[get_current_user] = lambda: {
        "sub": "no-name-user",
        "preferred_username": "nameless",
    }

    response = client.get("/api/profile/me")

    assert response.status_code == 200
    assert response.json()["name"] == "nameless"
    assert response.json()["email"] == ""


# ---------------------------------------------------------------------------
# Favorites
# ---------------------------------------------------------------------------

# A new user has no favorites
def test_get_empty_favorites(client):
    response = client.get("/api/profile/me/favorites")

    assert response.status_code == 200
    assert response.json() == []


# Adding a favorite returns 204 and the listing shows up in the list
def test_add_favorite(client):
    response = client.put("/api/profile/me/favorites/42")

    assert response.status_code == 204
    assert client.get("/api/profile/me/favorites").json() == [42]


# Adding the same favorite twice only stores it once
def test_add_same_favorite_twice(client):
    client.put("/api/profile/me/favorites/42")
    response = client.put("/api/profile/me/favorites/42")

    assert response.status_code == 204
    assert client.get("/api/profile/me/favorites").json() == [42]


# Favorites are returned sorted by listing id
def test_favorites_are_sorted(client):
    client.put("/api/profile/me/favorites/7")
    client.put("/api/profile/me/favorites/3")

    assert client.get("/api/profile/me/favorites").json() == [3, 7]


# Removing a favorite deletes it from the list
def test_remove_favorite(client):
    client.put("/api/profile/me/favorites/42")
    response = client.delete("/api/profile/me/favorites/42")

    assert response.status_code == 204
    assert client.get("/api/profile/me/favorites").json() == []


# Removing a favorite that does not exist is not an error
def test_remove_missing_favorite(client):
    response = client.delete("/api/profile/me/favorites/99")

    assert response.status_code == 204


# A user only sees their own favorites
def test_users_only_see_their_own_favorites(client):
    client.put("/api/profile/me/favorites/42")

    # Switch to another user
    main.app.dependency_overrides[get_current_user] = fake_other_user

    assert client.get("/api/profile/me/favorites").json() == []


# ---------------------------------------------------------------------------
# Failed requests: invalid input (REQ7)
# ---------------------------------------------------------------------------

# Listing id 0 is not valid
def test_add_favorite_with_zero_id(client):
    response = client.put("/api/profile/me/favorites/0")

    assert response.status_code == 422


# A negative listing id is not valid
def test_add_favorite_with_negative_id(client):
    response = client.put("/api/profile/me/favorites/-5")

    assert response.status_code == 422


# A listing id that is not a number is not valid
def test_add_favorite_with_text_id(client):
    response = client.put("/api/profile/me/favorites/abc")

    assert response.status_code == 422


# An empty name is rejected
def test_update_profile_with_empty_name(client):
    response = client.put("/api/profile/me", json={"name": ""})

    assert response.status_code == 422


# A name longer than 150 characters is rejected
def test_update_profile_with_too_long_name(client):
    response = client.put("/api/profile/me", json={"name": "a" * 151})

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Failed requests: authentication (REQ7, REQ19)
# These tests use the real token check in auth.py instead of the fake user.
# ---------------------------------------------------------------------------

ISSUER = "https://keycloak.example.com/realms/unideal"
AUDIENCE = "unideal-profile"
CLIENT_ID = "unideal-frontend"


@pytest.fixture
def signing_key():
    # A test RSA key pair, standing in for Keycloak's signing key
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def real_auth(client, monkeypatch, signing_key):
    # Use the real authentication instead of the fake user
    main.app.dependency_overrides.pop(get_current_user, None)

    monkeypatch.setenv("KEYCLOAK_ISSUER", ISSUER)
    monkeypatch.setenv("KEYCLOAK_JWKS_URL", "https://keycloak.example.com/certs")
    monkeypatch.setenv("KEYCLOAK_AUDIENCE", AUDIENCE)
    monkeypatch.setenv("KEYCLOAK_ALLOWED_CLIENT", CLIENT_ID)

    # Return the test public key instead of fetching it from Keycloak
    class FakeJWKClient:
        def get_signing_key_from_jwt(self, token):
            return SimpleNamespace(key=signing_key.public_key())

    monkeypatch.setattr(auth, "get_jwks_client", lambda url: FakeJWKClient())

    return client


def make_token(signing_key, **changes):
    claims = {
        "sub": "token-user-789",
        "iss": ISSUER,
        "aud": AUDIENCE,
        "azp": CLIENT_ID,
        "exp": int(time.time()) + 300,
        "name": "Token User",
        "email": "token@example.com",
    }
    claims.update(changes)
    return jwt.encode(claims, signing_key, algorithm="RS256")


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


# A request without a token is rejected
def test_get_profile_without_token(real_auth):
    response = real_auth.get("/api/profile/me")

    assert response.status_code == 401


# Saving a favorite without a token is rejected
def test_add_favorite_without_token(real_auth):
    response = real_auth.put("/api/profile/me/favorites/42")

    assert response.status_code == 401


# A valid token from Keycloak is accepted
def test_valid_token_is_accepted(real_auth, signing_key):
    response = real_auth.get(
        "/api/profile/me",
        headers=bearer(make_token(signing_key)),
    )

    assert response.status_code == 200
    assert response.json()["id"] == "token-user-789"


# An expired token is rejected
def test_expired_token_is_rejected(real_auth, signing_key):
    token = make_token(signing_key, exp=int(time.time()) - 120)

    response = real_auth.get("/api/profile/me", headers=bearer(token))

    assert response.status_code == 401


# A token meant for another API (wrong audience) is rejected
def test_token_with_wrong_audience_is_rejected(real_auth, signing_key):
    token = make_token(signing_key, aud="some-other-api")

    response = real_auth.get("/api/profile/me", headers=bearer(token))

    assert response.status_code == 401


# A token issued to another client application is rejected
def test_token_from_wrong_client_is_rejected(real_auth, signing_key):
    token = make_token(signing_key, azp="some-other-app")

    response = real_auth.get("/api/profile/me", headers=bearer(token))

    assert response.status_code == 401


# A token signed with another key (forged) is rejected
def test_forged_token_is_rejected(real_auth):
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    response = real_auth.get(
        "/api/profile/me",
        headers=bearer(make_token(other_key)),
    )

    assert response.status_code == 401


# Without Keycloak settings the service answers 503 instead of letting anyone in
def test_missing_auth_configuration(real_auth, monkeypatch, signing_key):
    monkeypatch.delenv("KEYCLOAK_ISSUER")

    response = real_auth.get(
        "/api/profile/me",
        headers=bearer(make_token(signing_key)),
    )

    assert response.status_code == 503
