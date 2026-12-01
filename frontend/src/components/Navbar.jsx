import { useEffect, useState } from 'react';
import { NavLink, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';
import { browseUrl } from '../services/listingService.js';

export default function Navbar() {
  const navigate = useNavigate();
  const { authenticated, username, login, logout } = useAuth();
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
        <NavLink to="/" className="brand">Unideal</NavLink>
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
            <>
              <span className="nav-user">{username}</span>
              <button type="button" className="nav-button" onClick={logout}>Log out</button>
            </>
          ) : (
            <button type="button" className="nav-button" onClick={() => login()}>Log in</button>
          )}
          {/* Profile sits on its own at the far right */}
          <NavLink to="/profile" className="nav-profile">Profile</NavLink>
        </nav>
      </div>
    </header>
  );
}
