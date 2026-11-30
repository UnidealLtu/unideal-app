// Wrap a route element to require login. Not logged in -> Keycloak login,
// then Keycloak sends the user back to the same URL.
import { useEffect } from 'react';
import { useAuth } from './AuthContext.jsx';

export default function RequireAuth({ children }) {
  const { authenticated, login } = useAuth();

  useEffect(() => {
    if (!authenticated) login(window.location.href);
  }, [authenticated, login]);

  if (!authenticated) return <p>Redirecting to login...</p>;
  return children;
}
