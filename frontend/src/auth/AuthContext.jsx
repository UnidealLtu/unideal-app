// Makes login state available to the whole app via useAuth().
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import keycloak, { initKeycloak } from '../keycloak.js';

const AuthContext = createContext(null);

const readState = () => ({
  authenticated: Boolean(keycloak.authenticated),
  sub: keycloak.tokenParsed?.sub ?? null,
  name: keycloak.tokenParsed?.name ?? null,
  username: keycloak.tokenParsed?.preferred_username ?? null,
  email: keycloak.tokenParsed?.email ?? null,
});

export function AuthProvider({ children }) {
  const [ready, setReady] = useState(false);
  const [error, setError] = useState(false);
  const [state, setState] = useState(readState);

  useEffect(() => {
    const sync = () => setState(readState());
    keycloak.onAuthSuccess = sync;
    keycloak.onAuthRefreshSuccess = sync;
    keycloak.onAuthLogout = sync;
    keycloak.onAuthRefreshError = () => {
      keycloak.clearToken();
      sync();
    };

    initKeycloak()
      .then(sync)
      .catch((err) => {
        console.error('Keycloak init failed', err);
        setError(true);
      })
      .finally(() => setReady(true));
  }, []);

  const login = useCallback(
    (redirectUri = window.location.href) => keycloak.login({ redirectUri }),
    []
  );

  const logout = useCallback(
    () => keycloak.logout({ redirectUri: `${window.location.origin}/` }),
    []
  );

  // Returns a valid access token (refreshed if it expires within 30 s),
  // or null if the user is not logged in. Use it for backend calls later:
  //   headers: { Authorization: `Bearer ${await getToken()}` }
  const getToken = useCallback(async () => {
    if (!keycloak.authenticated) return null;
    try {
      await keycloak.updateToken(30);
      return keycloak.token;
    } catch {
      keycloak.clearToken();
      setState(readState());
      return null;
    }
  }, []);

  const value = useMemo(
    () => ({ ...state, login, logout, getToken }),
    [state, login, logout, getToken]
  );

  if (!ready) return <p className="container">Loading...</p>;

  return (
    <AuthContext.Provider value={value}>
      {error && (
        <p className="error container" role="alert">
          Could not reach the login server. You can still browse listings.
        </p>
      )}
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
