// Saved (favorite) listings, for a future favorites-service.
// For now data lives in localStorage. Swap these for fetch() calls later.
// User identity comes from Keycloak (see auth/AuthContext.jsx).

const FAV_KEY = 'unideal.favorites';

export async function getFavoriteIds() {
  return JSON.parse(localStorage.getItem(FAV_KEY) || '[]');
}

export async function toggleFavorite(listingId) {
  const ids = await getFavoriteIds();
  const next = ids.includes(listingId) ? ids.filter((id) => id !== listingId) : [...ids, listingId];
  localStorage.setItem(FAV_KEY, JSON.stringify(next));
  return next;
}
