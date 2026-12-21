from io import BytesIO
from pathlib import Path
from uuid import uuid4
from datetime import datetime
from contextlib import asynccontextmanager
import logging

from rabbitmq_events import publish_listing_deleted

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    File,
    UploadFile,
    status,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from PIL import Image, ImageOps, UnidentifiedImageError

from database import Base, engine, get_db
from models import Listing
from auth import get_current_user


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="UniDeal Listings API",
    lifespan=lifespan,
)


UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads",
)


# Error responses shown in the API documentation
class ErrorResponse(BaseModel):
    detail: str


ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Invalid or unsupported image file"},
    401: {"model": ErrorResponse, "description": "Missing or invalid access token"},
    403: {"model": ErrorResponse, "description": "Not the listing owner or an administrator"},
    404: {"model": ErrorResponse, "description": "Listing not found"},
    413: {"model": ErrorResponse, "description": "Image is too large"},
    503: {"model": ErrorResponse, "description": "A required service (Keycloak or RabbitMQ) is unavailable"},
}


def errors(*codes):
    return {code: ERROR_RESPONSES[code] for code in codes}


class ListingCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=1000)
    price: int = Field(gt=0)
    location: str = Field(min_length=1, max_length=100)
    category: str = Field(default="Other", max_length=50)
    imageUrl: str | None = Field(
        default=None,
        max_length=500,
    )

    # Kept for compatibility with the current frontend.
    # These values are NOT trusted when creating
    # or updating listings.
    sellerId: str | None = Field(
        default=None,
        max_length=100,
    )
    sellerName: str | None = Field(
        default=None,
        max_length=150,
    )
    sellerEmail: str | None = Field(
        default=None,
        max_length=254,
    )


# Public response model.
# sellerEmail is intentionally excluded (REQ20)
# and is only available via the protected
# /api/listings/{listing_id}/contact endpoint.
class ListingPublic(BaseModel):
    id: int
    title: str
    description: str
    price: int
    location: str
    category: str
    imageUrl: str | None = None
    sellerId: str | None = None
    sellerName: str | None = None
    createdAt: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


# Seller contact information (login required).
class SellerContact(BaseModel):
    sellerName: str | None = None
    sellerEmail: str | None = None


# Response returned after a successful image upload.
class ImageUploadResponse(BaseModel):
    imageUrl: str


SELLER_FIELDS = {
    "sellerId",
    "sellerName",
    "sellerEmail",
}


# Check editing permissions.
# The listing owner or a listings-admin
# can edit a listing.
def check_listing_owner(
    listing: Listing,
    user: dict,
):
    roles = user.get(
        "realm_access", {}
    ).get("roles", [])

    is_admin = "listings-admin" in roles
    is_owner = listing.sellerId == user["sub"]

    if not is_owner and not is_admin:
        raise HTTPException(
            status_code=403,
            detail=(
                "You are not allowed to "
                "modify this listing"
            ),
        )


# Check deletion permissions.
# The listing owner or a listings-admin
# can delete a listing.
def check_listing_delete_permission(
    listing: Listing,
    user: dict,
):
    roles = user.get(
        "realm_access", {}
    ).get("roles", [])

    is_admin = "listings-admin" in roles
    is_owner = listing.sellerId == user["sub"]

    if not is_owner and not is_admin:
        raise HTTPException(
            status_code=403,
            detail=(
                "You are not allowed to "
                "delete this listing"
            ),
        )


# GET: Retrieve all listings (public)
@app.get(
    "/api/listings",
    response_model=list[ListingPublic],
)
def get_listings(
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Listing).order_by(
            Listing.id.desc()
        )
    ).all()


# GET: Retrieve a specific listing (public)
@app.get(
    "/api/listings/{listing_id}",
    response_model=ListingPublic,
    responses=errors(404),
)
def get_listing(
    listing_id: int,
    db: Session = Depends(get_db),
):
    listing = db.get(
        Listing,
        listing_id,
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Listing not found",
        )

    return listing


# GET: Retrieve seller contact information
# for a listing (login required)
@app.get(
    "/api/listings/{listing_id}/contact",
    response_model=SellerContact,
    responses=errors(401, 404, 503),
)
def get_listing_contact(
    listing_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    listing = db.get(
        Listing,
        listing_id,
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Listing not found",
        )

    return SellerContact(
        sellerName=listing.sellerName,
        sellerEmail=listing.sellerEmail,
    )


# POST: Create a listing (login required)
@app.post(
    "/api/listings",
    response_model=ListingPublic,
    status_code=status.HTTP_201_CREATED,
    responses=errors(401, 503),
)
def create_listing(
    listing: ListingCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    listing_data = listing.model_dump(
        exclude=SELLER_FIELDS
    )

    new_listing = Listing(
        **listing_data,
        sellerId=user["sub"],
        sellerName=(
            user.get("name")
            or user.get("preferred_username")
            or "User"
        )[:150],
        sellerEmail=(
            user.get("email") or None
        ),
    )

    db.add(new_listing)
    db.commit()
    db.refresh(new_listing)

    return new_listing


# PUT: Update a listing (owner or admin)
@app.put(
    "/api/listings/{listing_id}",
    response_model=ListingPublic,
    responses=errors(401, 403, 404, 503),
)
def update_listing(
    listing_id: int,
    updated_data: ListingCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    listing = db.get(
        Listing,
        listing_id,
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Listing not found",
        )

    # Allow editing by the owner
    # or a listings-admin.
    check_listing_owner(
        listing,
        user,
    )

    # Never allow users to change
    # listing ownership.
    changes = updated_data.model_dump(
        exclude=SELLER_FIELDS
    )

    for field, value in changes.items():
        setattr(
            listing,
            field,
            value,
        )

    db.commit()
    db.refresh(listing)

    return listing


# DELETE: Remove a listing (owner or admin)
@app.delete(
    "/api/listings/{listing_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=errors(401, 403, 404, 503),
)
def delete_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    listing = db.get(
        Listing,
        listing_id,
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Listing not found",
        )

    # Allow deletion by the owner
    # or a listings-admin.
    check_listing_delete_permission(
        listing,
        user,
    )

    # Delete the listing from PostgreSQL.
    db.delete(listing)
    db.commit()

    # Publish listing.deleted event to RabbitMQ.
    try:
        publish_listing_deleted(listing_id)

        logger.info(
            "Published listing.deleted "
            "event for listing %s",
            listing_id,
        )

    except Exception as exc:
        logger.exception(
            "Listing %s was deleted, "
            "but RabbitMQ event publishing failed",
            listing_id,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Listing was deleted, but "
                "favorites cleanup event "
                "could not be published"
            ),
        ) from exc

    return None


# POST: Upload an image (login required)
@app.post(
    "/api/images",
    response_model=ImageUploadResponse,
    status_code=201,
    responses=errors(400, 401, 413, 503),
)
async def upload_image(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    max_size = 5 * 1024 * 1024

    try:
        contents = await file.read(
            max_size + 1
        )
    finally:
        await file.close()

    if len(contents) > max_size:
        raise HTTPException(
            status_code=413,
            detail=(
                "Image must be smaller than 5 MB"
            ),
        )

    try:
        with Image.open(
            BytesIO(contents)
        ) as original:

            if original.format not in {
                "JPEG",
                "PNG",
                "WEBP",
            }:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Only JPG, PNG and WebP "
                        "are supported"
                    ),
                )

            if (
                original.width * original.height
                > 20_000_000
            ):
                raise HTTPException(
                    status_code=413,
                    detail=(
                        "Image dimensions "
                        "are too large"
                    ),
                )

            image = ImageOps.exif_transpose(
                original
            )

            image.thumbnail(
                (1600, 1600)
            )

            rgba = image.convert(
                "RGBA"
            )

            jpg = Image.new(
                "RGB",
                rgba.size,
                "white",
            )

            jpg.paste(
                rgba,
                mask=rgba.getchannel("A"),
            )

            filename = (
                f"{uuid4().hex}.jpg"
            )

            jpg.save(
                UPLOAD_DIR / filename,
                "JPEG",
                quality=85,
            )

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid image file",
        )

    return {
        "imageUrl": (
            f"/uploads/{filename}"
        )
    }