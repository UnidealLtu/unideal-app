import { useEffect, useState } from 'react';
import { NavLink, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';
import { browseUrl } from '../services/listingService.js';
import UserMenu from './UserMenu.jsx';
import CategoryMenu from './CategoryMenu.jsx';

export default function Navbar() {
  const navigate = useNavigate();
  const { authenticated, login } = useAuth();
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get('search') || '');

  // Keep the field in sync with the URL (e.g. when navigating back or clicking a category).
  useEffect(() => {
    setSearch(searchParams.get('search') || '');
  }, [searchParams]);

  const handleSubmit = (e) => {
    e.preventDefault();
    navigate(browseUrl({ category: searchParams.get('category') || '', search: search.trim() }));
  };

  return (
    <header className="navbar">
      <div className="container nav-inner">
        <NavLink to="/" className="brand">
        <img src="/logo.png" alt="UniDeal - startsida" width = {56} />
        </NavLink>
        <CategoryMenu />
        <form className="nav-search" role="search" onSubmit={handleSubmit}>
          <input
            type="search"
            placeholder="Search for items"
            aria-label="Search for items"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </form>
        <nav>
          <NavLink to="/" end>Browse</NavLink>
          <NavLink to="/listings/new">Sell</NavLink>
          {authenticated ? (
            <UserMenu />
          ) : (
            <button type="button" className="nav-button" onClick={() => login()}>Log in</button>
          )}
        </nav>
      </div>
    </header>
  );
}
