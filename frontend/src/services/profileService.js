import keycloak, { initKeycloak } from '../keycloak.js';

const API_URL = '/api/profile';

async function getAccessToken() {
  await initKeycloak();

  if (!keycloak.authenticated) {
    throw new Error('You must be logged in');
  }

  await keycloak.updateToken(30);

  if (!keycloak.token) {
    throw new Error('Missing access token');
  }

  return keycloak.token;
}

async function request(path, options = {}) {
  const token = await getAccessToken();

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : 'Profile request failed'
    );
  }

  return response.status === 204 ? null : response.json();
}

// Retrieve current Keycloak user's profile
export function getProfile() {
  return request('/me');
}

// Update profile name and location
export function updateProfile(data) {
  return request('/me', {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      name: data.name,
      location: data.location,
    }),
  });
}

// Retrieve saved listing IDs
export function getFavoriteIds() {
  return request('/me/favorites');
}

// Save or remove a favorite
export async function toggleFavorite(listingId) {
  const id = Number(listingId);
  const favorites = await getFavoriteIds();

  const isFavorite = favorites.includes(id);

  await request(
    `/me/favorites/${encodeURIComponent(id)}`,
    {
      method: isFavorite ? 'DELETE' : 'PUT',
    }
  );

  return getFavoriteIds();
}
