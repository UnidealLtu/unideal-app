from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Path, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import get_current_user
from database import Base, engine, get_db
from models import UserProfile, Favorite


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="UniDeal Profile API",
    lifespan=lifespan,
)


# Error responses shown in the API documentation (REQ15)
class ErrorResponse(BaseModel):
    detail: str


ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Missing or invalid access token"},
    503: {"model": ErrorResponse, "description": "Keycloak is unavailable or not configured"},
}


def errors(*codes):
    return {code: ERROR_RESPONSES[code] for code in codes}


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)


class ProfileResponse(BaseModel):
    id: str
    name: str
    email: str


def profile_response(user, profile):
    return {
        "id": user["sub"],
        "name": (
            profile.display_name
            if profile and profile.display_name
            else user.get("name")
            or user.get("preferred_username")
            or "User"
        ),
        "email": user.get("email", ""),
    }


# GET: Retrieve the logged-in user's profile
@app.get("/api/profile/me", response_model=ProfileResponse, responses=errors(401, 503))
def get_profile(
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    profile = db.get(UserProfile, user["sub"])
    return profile_response(user, profile)


# PUT: Update the logged-in user's profile
@app.put("/api/profile/me", response_model=ProfileResponse, responses=errors(401, 503))
def update_profile(
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    profile = db.get(UserProfile, user["sub"])

    if profile is None:
        profile = UserProfile(user_id=user["sub"])
        db.add(profile)

    changes = data.model_dump(exclude_unset=True)

    if "name" in changes:
        profile.display_name = changes["name"]

    db.commit()
    db.refresh(profile)

    return profile_response(user, profile)


# GET: Retrieve the logged-in user's favorites
@app.get("/api/profile/me/favorites", response_model=list[int], responses=errors(401, 503))
def get_favorites(
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    ids = db.scalars(
        select(Favorite.listing_id)
        .where(Favorite.user_id == user["sub"])
        .order_by(Favorite.listing_id)
    ).all()

    return ids


# PUT: Save a listing as a favorite
@app.put(
    "/api/profile/me/favorites/{listing_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=errors(401, 503),
)
def add_favorite(
    listing_id: int = Path(gt=0),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    key = (user["sub"], listing_id)

    if db.get(Favorite, key) is None:
        db.add(
            Favorite(
                user_id=user["sub"],
                listing_id=listing_id,
            )
        )
        db.commit()

    return None


# DELETE: Remove a favorite
@app.delete(
    "/api/profile/me/favorites/{listing_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=errors(401, 503),
)
def remove_favorite(
    listing_id: int = Path(gt=0),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    favorite = db.get(
        Favorite,
        (user["sub"], listing_id),
    )

    if favorite is not None:
        db.delete(favorite)
        db.commit()

    return None