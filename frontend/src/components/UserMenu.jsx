import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';

const icon = (d) => (
  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={d} />
  </svg>
);

const items = [
  { to: '/profile', label: 'My profile', d: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0' },
  { to: '/profile#my-listings', label: 'My listings', d: 'M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8zM7.5 7.5h.01' },
  { to: '/profile#saved', label: 'Saved', d: 'M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21.2l8.8-8.8a5.5 5.5 0 0 0 0-7.8z' },
];

export default function UserMenu() {
  const { username, email, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const location = useLocation();

  // Close when navigating, clicking outside or pressing Escape.
  useEffect(() => setOpen(false), [location]);
  useEffect(() => {
    if (!open) return;
    const onClick = (e) => !ref.current.contains(e.target) && setOpen(false);
    const onKey = (e) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('mousedown', onClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onClick);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const avatar = <span className="avatar">{username[0].toUpperCase()}</span>;

  return (
    <div className="user-menu" ref={ref}>
      <button type="button" className="user-menu-trigger" aria-expanded={open} onClick={() => setOpen(!open)}>
        {avatar}
        {username}
      </button>
      {open && (
        <div className="user-menu-dropdown">
          <div className="user-menu-header">
            {avatar}
            <div>
              <strong>{username}</strong>
              {email && <div className="muted">{email}</div>}
            </div>
          </div>
          {items.map(({ to, label, d }) => (
            <Link key={to} to={to}>{icon(d)}{label}</Link>
          ))}
          <button type="button" className="user-menu-logout" onClick={logout}>
            {icon('M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9')}
            Log out
          </button>
        </div>
      )}
    </div>
  );
}
