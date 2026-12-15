
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import keycloak from '../keycloak.js';
import { useAuth } from '../auth/AuthContext.jsx';

import {
  getListing,
  getSellerContact,
  deleteListing,
  formatPrice,
  PLACEHOLDER_IMAGE
} from '../services/listingService.js';

import {
  getFavoriteIds,
  toggleFavorite
} from '../services/profileService.js';

export default function ListingDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { authenticated, sub } = useAuth();

  const [listing, setListing] = useState(undefined);
  const [favorites, setFavorites] = useState([]);
  const [error, setError] = useState('');
  const [contact, setContact] = useState(null);

  // Seller contact information is only available to logged-in users
  useEffect(() => {
    let active = true;

    setContact(null);

    if (authenticated) {
      getSellerContact(id)
        .then((data) => active && setContact(data))
        .catch(() => active && setContact(null));
    }

    return () => {
      active = false;
    };
  }, [id, authenticated]);

  useEffect(() => {
    let active = true;

    setListing(undefined);
    setError('');

    // Get listing information
    getListing(id)
      .then((data) => {
        if (active) setListing(data ?? null);
      })
      .catch(() => {
        if (active) setError('Could not load listing.');
      });

    // Favorites are only available to logged-in users
    if (authenticated) {
      getFavoriteIds()
        .then((favoriteIds) => active && setFavorites(favoriteIds))
        .catch(() => active && setFavorites([]));
    } else {
      setFavorites([]);
    }

    return () => {
      active = false;
    };
  }, [id, authenticated]);

  if (error) return <p>{error}</p>;
  if (listing === undefined) return <p>Loading...</p>;

  if (listing === null) {
    return (
      <p>
        Listing not found. <Link to="/">Back</Link>
      </p>
    );
  }

  // Check if the logged-in user owns the listing
  const isOwner = authenticated && Boolean(sub) && listing.sellerId === sub;

  // Check if the logged-in user has the listings-admin role
  const isAdmin =
    keycloak.authenticated === true &&
    keycloak.tokenParsed?.realm_access?.roles?.includes(
      'listings-admin'
    ) === true;

  // Owners and admins can edit and delete listings
  const canEdit = isOwner || isAdmin;
  const canDelete = isOwner || isAdmin;

  const isFavorite = favorites.includes(listing.id);

  const handleFavorite = async () => {
    if (!authenticated) return;

    try {
      const updatedFavorites = await toggleFavorite(listing.id);
      setFavorites(updatedFavorites);
      setError('');
    } catch {
      setError('Could not update favorites.');
    }
  };

  const handleDelete = async () => {
    // Only the owner or an admin can delete
    if (!canDelete) return;

    if (!window.confirm('Delete this listing?')) return;

    try {
      await deleteListing(listing.id);
      navigate('/profile');
    } catch {
      setError('Could not delete listing.');
    }
  };

  return (
    <div className="detail">

      {/* Left column: Image and favorite button */}
      <div className="detail-image-section">

        <img
          src={listing.imageUrl || PLACEHOLDER_IMAGE}
          alt={listing.title}
        />

        {/* Favorite button for logged-in users, not on their own listing */}
        {!isOwner && (authenticated ? (
          <button
            className="favorite-button"
            onClick={handleFavorite}
          >
            {isFavorite ? '♥ Saved' : '♡ Save Favorite'}
          </button>
        ) : (
          <p className="muted">
            Log in to save this listing.
          </p>
        ))}

      </div>

      {/* Right column: Listing information */}
      <div className="listing-info">

        {/* Product name */}
        <h1>{listing.title}</h1>

        {/* Price */}
        <p className="price big">
          {formatPrice(listing.price)}
        </p>

        {/* Location */}
        <h3>Location</h3>
        <p className="listing-detail-text">
          {listing.location}
        </p>

        {/* Seller */}
        <h3>Seller</h3>
        <p className="listing-detail-text">
          {listing.sellerName}
        </p>

        {/* Description */}
        <h3>Description</h3>
        <p className="listing-detail-text">
          {listing.description}
        </p>

        {/* Contact seller */}
        <h3>Contact seller</h3>

        {!authenticated ? (
          <button onClick={() => keycloak.login()}>
            Log in to contact the seller
          </button>
        ) : contact?.sellerEmail ? (
          <a
            className="listing-detail-text"
            href={`mailto:${contact.sellerEmail}`}
          >
            {contact.sellerEmail}
          </a>
        ) : (
          <p className="listing-detail-text">
            Contact information unavailable.
          </p>
        )}

        {/* Edit and Delete for listing owners and admins */}
        {(canEdit || canDelete) && (
          <div className="actions">

            {canEdit && (
              <Link
                className="button"
                to={`/listings/${listing.id}/edit`}
              >
                Edit
              </Link>
            )}

            {canDelete && (
              <button
                className="danger"
                onClick={handleDelete}
              >
                Delete
              </button>
            )}

          </div>
        )}

      </div>
    </div>
  );
}
