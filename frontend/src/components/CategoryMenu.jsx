import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { CATEGORIES, browseUrl } from '../services/listingService.js';
import useDropdown from '../hooks/useDropdown.js';

const items = [{ label: 'All categories', value: '' }, ...CATEGORIES.map((c) => ({ label: c, value: c }))];

export default function CategoryMenu() {
  const { open, setOpen, ref } = useDropdown();
  const { pathname } = useLocation();
  const [searchParams] = useSearchParams();
  const onHome = pathname === '/';
  const current = onHome ? searchParams.get('category') || '' : '';
  const search = onHome ? searchParams.get('search') || '' : '';

  return (
    <div className="category-menu" ref={ref}>
      <button type="button" className="category-menu-trigger" aria-expanded={open} onClick={() => setOpen(!open)}>
        Categories <span aria-hidden="true">▾</span>
      </button>
      {open && (
        <div className="dropdown category-menu-dropdown">
          <div className="dropdown-title">Search in</div>
          {items.map(({ label, value }) => (
            <Link key={label} to={browseUrl({ category: value, search })}>
              {label}
              {current === value && <span aria-label="selected">✓</span>}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
