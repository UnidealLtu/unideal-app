// /login: the password is entered at Keycloak, not here.
// Starts the Keycloak login and returns to the home page afterwards.
import { useEffect } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext.jsx';

export default function LoginPage() {
  const { authenticated, login } = useAuth();

  useEffect(() => {
    // Return to "/" rather than "/login" to avoid landing here again.
    if (!authenticated) login(`${window.location.origin}/`);
  }, [authenticated, login]);

  if (authenticated) return <Navigate to="/" replace />;
  return <p>Redirecting to login...</p>;
}
