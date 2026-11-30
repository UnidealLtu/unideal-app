import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  CATEGORIES,
  createListing,
  getListing,
  updateListing,
  uploadListingImage
} from '../services/listingService.js';
import { getProfile } from '../services/profileService.js';

const empty = { title: '', description: '', price: '', category: CATEGORIES[0], imageUrl: '' };

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_IMAGE_SIZE = 5 * 1024 * 1024;

export default function ListingFormPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [form, setForm] = useState(empty);
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Load listing information when editing
  useEffect(() => {
    let active = true;
    setError('');
    setImageFile(null);

    if (!id) {
      setForm({ ...empty });
      setLoading(false);
      return;
    }

    setLoading(true);
    getListing(id)
      .then((listing) => {
        if (!active) return;
        if (!listing) {
          setError('Listing not found.');
          return;
        }
        setForm({
          title: listing.title ?? '',
          description: listing.description ?? '',
          price: String(listing.price),
          category: listing.category ?? CATEGORIES[0],
          imageUrl: listing.imageUrl ?? ''
        });
      })
      .catch(() => active && setError('Could not load listing.'))
      .finally(() => active && setLoading(false));

    return () => {
      active = false;
    };
  }, [id]);

  // Create an image preview when a file is selected
  useEffect(() => {
    if (!imageFile) {
      setImagePreview('');
      return;
    }
    const previewUrl = URL.createObjectURL(imageFile);
    setImagePreview(previewUrl);
    return () => URL.revokeObjectURL(previewUrl);
  }, [imageFile]);

  const set = (field) => (e) => setForm((previous) => ({ ...previous, [field]: e.target.value }));

  const handleFile = (e) => {
    const file = e.target.files?.[0];
    if (!file) {
      setImageFile(null);
      return;
    }

    let problem = '';
    if (!ALLOWED_TYPES.includes(file.type)) problem = 'Only JPG, PNG and WebP images are supported.';
    else if (file.size > MAX_IMAGE_SIZE) problem = 'Image must be smaller than 5 MB.';

    setError(problem);
    if (problem) e.target.value = '';
    setImageFile(problem ? null : file);
  };

  // Create or update listing
  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);

    try {
      // Seller information comes from the profile
      const profile = await getProfile();
      if (!profile?.id || !profile.name || !profile.email || !profile.location) {
        throw new Error('Complete your profile before publishing a listing.');
      }

      // Upload image if the user selected a new one
      const imageUrl = imageFile ? await uploadListingImage(imageFile) : form.imageUrl || null;

      const data = {
        title: form.title.trim(),
        description: form.description.trim(),
        price: Number(form.price),
        category: form.category,
        imageUrl,
        location: profile.location,
        sellerId: profile.id,
        sellerName: profile.name,
        sellerEmail: profile.email
      };

      if (id) {
        await updateListing(id, data);
        navigate(`/listings/${id}`);
      } else {
        const created = await createListing(data);
        navigate(`/listings/${created.id}`);
      }
    } catch (err) {
      console.error(err);
      setError(err.message || 'Could not save listing.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <p>Loading listing...</p>;

  return (
    <form className="form form-centered" onSubmit={handleSubmit}>
      <h1>{id ? 'Edit listing' : 'Sell a product'}</h1>

      <label>
        Title
        <input required maxLength={150} value={form.title} onChange={set('title')} />
      </label>

      <label>
        Description
        <textarea rows="4" maxLength={1000} value={form.description} onChange={set('description')} />
      </label>

      <label>
        Price (kr)
        <input required type="number" min="1" step="1" value={form.price} onChange={set('price')} />
      </label>

      <label>
        Category
        <select value={form.category} onChange={set('category')}>
          {CATEGORIES.map((category) => <option key={category} value={category}>{category}</option>)}
        </select>
      </label>

      <label>
        Product image
        <input key={id || 'new'} type="file" accept={ALLOWED_TYPES.join(',')} onChange={handleFile} />
      </label>
      <p className="muted">JPG, PNG or WebP. Maximum 5 MB.</p>

      {(imagePreview || form.imageUrl) && (
        <img className="preview" src={imagePreview || form.imageUrl} alt="Listing preview" />
      )}

      {error && <p className="error" role="alert">{error}</p>}

      <button type="submit" disabled={saving || loading}>
        {saving ? 'Saving...' : id ? 'Save changes' : 'Publish listing'}
      </button>
    </form>
  );
}
