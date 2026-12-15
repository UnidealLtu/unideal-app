
import keycloak, { initKeycloak } from '../keycloak';

const API_URL = '/api/listings';

export const PLACEHOLDER_IMAGE = 'https://placehold.co/600x450?text=No+image';

const priceFormat = new Intl.NumberFormat('sv-SE', {
  style: 'currency',
  currency: 'SEK',
  maximumFractionDigits: 0,
});

export function formatPrice(price) {
  return priceFormat.format(Number(price));
}

// Alphabetical, with "Other" last as the catch-all.
export const CATEGORIES = [
  'Animals & Supplies',
  'Clothing',
  'Collectibles',
  'Electronics',
  'Furniture & Decor',
  'Hobbies',
  'Home & Household',
  'Housing & Real Estate',
  'Literature',
  'Services',
  'Sports',
  'Vehicles',
  'Other',
];

// URL for the browse page with optional category and search filters.
export function browseUrl({ category = '', search = '' } = {}) {
  const params = new URLSearchParams();

  if (category) params.set('category', category);
  if (search) params.set('search', search);

  const query = params.toString();
  return query ? `/?${query}` : '/';
}

// Get a valid Keycloak access token for protected requests.
async function getAccessToken() {
  // Ensure Keycloak has been initialized.
  await initKeycloak();

  if (!keycloak.authenticated) {
    throw new Error('You must be logged in to perform this action');
  }

  // Refresh the access token if it expires within 30 seconds.
  try {
    await keycloak.updateToken(30);
  } catch {
    throw new Error('Your session has expired. Please log in again');
  }

  if (!keycloak.token) {
    throw new Error('Missing access token. Please log in again');
  }

  return keycloak.token;
}

// Fetch helper with authentication for protected requests.
// GET requests remain public.
async function request(
  url,
  options,
  errorMessage,
  { notFoundAsNull = false } = {}
) {
  const method = (options?.method || 'GET').toUpperCase();

  let requestOptions = options;

  // POST, PUT, PATCH and DELETE require authentication.
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const token = await getAccessToken();

    requestOptions = {
      ...options,
      headers: {
        ...options?.headers,
        Authorization: `Bearer ${token}`,
      },
    };
  }

  const response = await fetch(url, requestOptions);

  if (notFoundAsNull && response.status === 404) {
    return null;
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);

    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : errorMessage
    );
  }

  return response.status === 204 ? null : response.json();
}

const listingUrl = (id) =>
  `${API_URL}/${encodeURIComponent(id)}`;

// Request options for sending a listing as JSON to FastAPI.
function jsonListing(method, data) {
  return {
    method,
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      title: data.title,
      description: data.description ?? '',
      price: Number(data.price),
      location: data.location,
      category: data.category,
      imageUrl: data.imageUrl || null,
    }),
  };
}

// GET: Retrieve all listings.
export async function getListings({ search = '', category = '' } = {}) {
  const listings = await request(
    API_URL,
    undefined,
    'Failed to fetch listings'
  );

  const q = search.trim().toLowerCase();

  return listings
    .filter((listing) => !category || listing.category === category)
    .filter(
      (listing) =>
        !q ||
        listing.title.toLowerCase().includes(q) ||
        (listing.description || '').toLowerCase().includes(q)
    )
    .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
}

// GET: Retrieve one listing.
export function getListing(id) {
  return request(
    listingUrl(id),
    undefined,
    'Failed to fetch listing',
    { notFoundAsNull: true }
  );
}

// GET: Retrieve the seller's contact information (authentication required).
export async function getSellerContact(id) {
  const token = await getAccessToken();

  return request(
    `${listingUrl(id)}/contact`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
    'Failed to fetch seller contact'
  );
}

// GET: Retrieve listings belonging to a seller.
export async function getListingsBySeller(sellerId) {
  const listings = await getListings();

  return listings.filter(
    (listing) => listing.sellerId === sellerId
  );
}

// POST: Create a listing (authentication required).
export function createListing(data) {
  return request(
    API_URL,
    jsonListing('POST', data),
    'Failed to create listing'
  );
}

// PUT: Update a listing (authentication required).
export function updateListing(id, data) {
  return request(
    listingUrl(id),
    jsonListing('PUT', data),
    'Failed to update listing'
  );
}

// DELETE: Delete a listing (authentication required).
export async function deleteListing(id) {
  await request(
    listingUrl(id),
    { method: 'DELETE' },
    'Failed to delete listing'
  );
}

// POST: Upload an image (authentication required).
export async function uploadListingImage(file) {
  const formData = new FormData();
  formData.append('file', file);

  const result = await request(
    '/api/images',
    {
      method: 'POST',
      body: formData,
    },
    'Could not upload image'
  );

  return result.imageUrl;
}
