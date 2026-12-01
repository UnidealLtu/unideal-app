
import os
from functools import lru_cache

import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWTError, PyJWKClientConnectionError

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache(maxsize=4)
def get_jwks_client(url: str):
    return PyJWKClient(url, timeout=5)


def unauthorized():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()

    issuer = os.getenv("KEYCLOAK_ISSUER")
    jwks_url = os.getenv("KEYCLOAK_JWKS_URL")
    audience = os.getenv("KEYCLOAK_AUDIENCE")
    allowed_client = os.getenv("KEYCLOAK_ALLOWED_CLIENT")

    if not all([issuer, jwks_url, audience, allowed_client]):
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured",
        )

    try:
        signing_key = get_jwks_client(
            jwks_url
        ).get_signing_key_from_jwt(credentials.credentials)

        claims = jwt.decode(
            credentials.credentials,
            signing_key.key,
            algorithms=["RS256"],
            audience=audience,
            issuer=issuer,
            options={
                "require": ["exp", "iss", "aud", "sub"]
            },
            leeway=30,
        )

    except PyJWKClientConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable",
        )

    except PyJWTError:
        raise unauthorized()

    if claims.get("azp") != allowed_client:
        raise unauthorized()

    return claims
