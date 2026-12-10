import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';
import ListingCard from '../components/ListingCard.jsx';
import { getListing, getListingsBySeller } from '../services/listingService.js';
import { getFavoriteIds, toggleFavorite } from '../services/profileService.js';

export default function ProfilePage() {
  const { sub } = useAuth();
  const { hash } = useLocation();
  const [loaded, setLoaded] = useState(false);
  const [myListings, setMyListings] = useState([]);
  const [saved, setSaved] = useState([]);

  const loadSaved = async (ids) => {
    const listings = await Promise.all(ids.map(getListing));
    setSaved(listings.filter(Boolean));
  };

  useEffect(() => {
    // Listings are owned by the Keycloak user id (the token's "sub").
    Promise.all([
      getListingsBySeller(sub).then(setMyListings),
      getFavoriteIds().then(loadSaved),
    ])
      .catch(console.error)
      .finally(() => setLoaded(true));
  }, [sub]);

  // Scroll to #my-listings / #saved when opened from the user menu.
  useEffect(() => {
    if (loaded && hash) document.getElementById(hash.slice(1))?.scrollIntoView();
  }, [loaded, hash]);

  if (!loaded) return <p>Loading...</p>;

  const handleUnsave = async (id) => loadSaved(await toggleFavorite(id));

  return (
    <div className="profile-columns">
      <section id="my-listings">
        <h2>My listings ({myListings.length})</h2>
        {myListings.length === 0 ? (
          <p className="muted">You have not listed anything yet.</p>
        ) : (
          <div className="grid">{myListings.map((l) => <ListingCard key={l.id} listing={l} />)}</div>
        )}
      </section>

      <section id="saved">
        <h2>Saved listings ({saved.length})</h2>
        {saved.length === 0 ? (
          <p className="muted">No saved listings.</p>
        ) : (
          <div className="grid">
            {saved.map((l) => (
              <ListingCard key={l.id} listing={l} isFavorite onToggleFavorite={handleUnsave} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
