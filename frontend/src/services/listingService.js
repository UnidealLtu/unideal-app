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

// fetch() that throws on error responses. Uses the backend's error message
// ("detail") when there is one, otherwise errorMessage.
// With notFoundAsNull, a 404 returns null instead of throwing.
async function request(url, options, errorMessage, { notFoundAsNull = false } = {}) {
  const response = await fetch(url, options);

  if (notFoundAsNull && response.status === 404) return null;

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === 'string' ? body.detail : errorMessage);
  }

  return response.status === 204 ? null : response.json();
}

const listingUrl = (id) => `${API_URL}/${encodeURIComponent(id)}`;

// Request options for sending a listing as JSON to FastAPI
function jsonListing(method, data) {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      title: data.title,
      description: data.description ?? '',
      price: Number(data.price),
      location: data.location,
      category: data.category,
      imageUrl: data.imageUrl || null,

      // Seller information from profile
      sellerId: data.sellerId ?? null,
      sellerName: data.sellerName ?? null,
      sellerEmail: data.sellerEmail ?? null,
    }),
  };
}

// GET: Retrieve all listings
export async function getListings({ search = '', category = '' } = {}) {
  const listings = await request(API_URL, undefined, 'Failed to fetch listings');
  const q = search.trim().toLowerCase();

  return listings
    .filter((listing) => !category || listing.category === category)
    .filter((listing) =>
      !q ||
      listing.title.toLowerCase().includes(q) ||
      (listing.description || '').toLowerCase().includes(q)
    )
    .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
}

// GET: Retrieve one listing (null if it does not exist)
export function getListing(id) {
  return request(listingUrl(id), undefined, 'Failed to fetch listing', { notFoundAsNull: true });
}

// GET: Retrieve listings belonging to a seller
export async function getListingsBySeller(sellerId) {
  const listings = await getListings();
  return listings.filter((listing) => listing.sellerId === sellerId);
}

// POST: Create a listing
export function createListing(data) {
  return request(API_URL, jsonListing('POST', data), 'Failed to create listing');
}

// PUT: Update a listing
export function updateListing(id, data) {
  return request(listingUrl(id), jsonListing('PUT', data), 'Failed to update listing');
}

// DELETE: Delete a listing
export async function deleteListing(id) {
  await request(listingUrl(id), { method: 'DELETE' }, 'Failed to delete listing');
}

// POST: Upload an image, returns its URL
export async function uploadListingImage(file) {
  const formData = new FormData();
  formData.append('file', file);

  const result = await request('/api/images', { method: 'POST', body: formData }, 'Could not upload image');
  return result.imageUrl;
}
